import ast
import json
import linecache
import sys
from dataclasses import dataclass
from pathlib import Path

from trace_viewer import render_html_document


"""
L'obiettivo del tracer non è sostituire un debugger, ma affiancarlo trasformando 
una singola esecuzione Python in un documento HTML leggibile:
- cattura chiamate, righe eseguite, return ed eccezioni con sys.settrace;
- limita la cattura ai package indicati, cosi evita rumore da librerie esterne;
- compatta i loop lunghi in riassunti;
- raggruppa gli eventi in blocchi navigabili nel grafo interattivo.
"""


# Informazioni statiche su un loop trovato nel sorgente con ast.
@dataclass
class LoopInfo:
    filename: str
    function: str
    start: int
    end: int
    source: str


# Singolo evento prodotto da sys.settrace durante l'esecuzione.
@dataclass
class TraceEvent:
    seq: int
    event_type: str
    function: str
    filename: str
    line: int
    code: str
    depth: int
    call_id: int
    args: dict
    locals: dict
    args_detail: dict
    return_value: object = None
    return_value_detail: object = None
    exception: str = ""
    loop: LoopInfo | None = None
    is_loop_header: bool = False


class TraceLogger:
    def __init__(
        self,
        trace_roots,
        html_diagram_path=None,
        max_value_len=80,
        max_loop_samples=2,
    ):
        self.trace_roots = [Path(root).resolve() for root in trace_roots]
        self.html_diagram_path = html_diagram_path
        self.max_value_len = max_value_len
        self.max_loop_samples = max_loop_samples
        self.events = []
        self.frame_call_ids = {}
        self.call_stack = []
        self.next_call_id = 1
        self.loop_cache = {}

    def run(self, func, *args, **kwargs):
        # sys.settrace installa una callback globale per il thread corrente.
        # Da questo momento Python chiamerà self._trace per call, line, return
        # ed exception fino al ripristino nel finally.
        try:
            sys.settrace(self._trace)
            result = func(*args, **kwargs)
        finally:
            sys.settrace(None)

        if self.html_diagram_path:
            self.write_html_diagram(self.html_diagram_path)

        return result

    def _trace(self, frame, event, arg):
        # Questa e la parte "core" del tracer: Python la invoca per ogni evento.
        # La prima decisione importante è filtrare subito i file fuori scope,
        # altrimenti il log verrebbe invaso da framework, standard library, ecc.
        filename = frame.f_code.co_filename

        if event == "call":
            if not self._should_trace(filename):
                return None

            if frame.f_code.co_name.startswith("<"):
                return None

            call_id = self.next_call_id
            self.next_call_id += 1
            self.frame_call_ids[id(frame)] = call_id
            self.call_stack.append(call_id)
            self._append_event(frame, "call", arg, call_id)
            return self._trace

        # Per gli eventi diversi da call tracciamo solo frame gia accettati.
        call_id = self.frame_call_ids.get(id(frame))

        if call_id is None:
            return None

        if event in {"line", "return", "exception"}:
            self._append_event(frame, event, arg, call_id)

        if event == "return":
            # Quando una funzione termina, rimuoviamo il frame dalle strutture
            # interne usate per ricostruire profondità e relazione chiamante/chiamato.
            self.frame_call_ids.pop(id(frame), None)

            if self.call_stack and self.call_stack[-1] == call_id:
                self.call_stack.pop()
            elif call_id in self.call_stack:
                self.call_stack.remove(call_id)

        return self._trace

    def _append_event(self, frame, event_type, arg, call_id):
        # Qui convertiamo il frame Python in un dato stabile e serializzabile.
        # Il viewer HTML non riceve frame vivi, ma una lista di TraceEvent.
        code = frame.f_code
        filename = code.co_filename
        line_no = frame.f_lineno
        source = linecache.getline(filename, line_no).strip()
        local_vars = frame.f_locals.copy()
        function_name = self._frame_function_name(frame)
        arg_names = self._visible_arg_names(code, local_vars)
        args = {
            name: self._format_value(local_vars[name])
            for name in arg_names
            if name in local_vars
        }
        args_detail = {
            name: self._format_detail_value(local_vars[name])
            for name in arg_names
            if name in local_vars
        }
        locals_only = {
            name: self._format_value(value)
            for name, value in local_vars.items()
            if name not in arg_names and name not in {"self", "cls"} and not name.startswith("__")
        }
        loop = self._find_loop(filename, function_name, line_no)
        exception = ""
        return_value = None
        return_value_detail = None

        if event_type == "exception":
            exc_type, exc_value, _ = arg
            exception = f"{exc_type.__name__}: {exc_value}"

        if event_type == "return":
            return_value = self._format_value(arg)
            return_value_detail = self._format_detail_value(arg)

        self.events.append(
            TraceEvent(
                seq=len(self.events) + 1,
                event_type=event_type,
                function=function_name,
                filename=filename,
                line=line_no,
                code=source,
                depth=max(len(self.call_stack) - 1, 0),
                call_id=call_id,
                args=args,
                locals=locals_only,
                args_detail=args_detail,
                return_value=return_value,
                return_value_detail=return_value_detail,
                exception=exception,
                loop=loop,
                is_loop_header=bool(loop and loop.start == line_no and event_type == "line"),
            )
        )

    def _should_trace(self, filename):
        # Whitelist dei path: è la leva che rende il tracer usabile in progetti
        # grandi, perché mantiene nel report solo il codice applicativo.
        path = Path(filename).resolve()
        return any(path == root or root in path.parents for root in self.trace_roots)

    def _frame_function_name(self, frame):
        # Recupera nomi leggibili anche con programmazione a oggetti.
        # Per i metodi il report mostra ClassName.method invece del solo method.
        code = frame.f_code
        local_vars = frame.f_locals
        qualname = getattr(code, "co_qualname", code.co_name)

        if "." in qualname and ".<locals>." not in qualname:
            return qualname

        if "self" in local_vars:
            return f"{local_vars['self'].__class__.__name__}.{code.co_name}"

        if "cls" in local_vars and isinstance(local_vars["cls"], type):
            return f"{local_vars['cls'].__name__}.{code.co_name}"

        return qualname.replace(".<locals>.", ".")

    def _visible_arg_names(self, code, local_vars):
        # Gli argomenti self/cls vengono esclusi perché nel report interessano
        # i dati di ingresso reali, non il riferimento all'istanza o alla classe.
        positional_count = code.co_argcount
        arg_names = list(code.co_varnames[:positional_count])
        kwonly_count = code.co_kwonlyargcount

        if kwonly_count:
            start = positional_count
            arg_names.extend(code.co_varnames[start : start + kwonly_count])

        return [
            name
            for name in arg_names
            if name not in {"self", "cls"}
        ]

    def _format_value(self, value):
        # Preview breve usata nei punti compatti del report.
        # Strutture grandi vengono descritte, non stampate per intero.
        if isinstance(value, dict):
            keys = list(value.keys())
            preview = ", ".join(str(key) for key in keys[:4])
            suffix = ", ..." if len(keys) > 4 else ""
            return f"dict({preview}{suffix})"

        if isinstance(value, list):
            return f"list(len={len(value)})"

        if isinstance(value, tuple):
            return f"tuple(len={len(value)})"

        if isinstance(value, set):
            return f"set(len={len(value)})"

        if isinstance(value, bytes):
            return f"bytes(len={len(value)})"

        text = repr(value)

        if len(text) > self.max_value_len:
            return f"<{type(value).__name__}>"

        return text

    def _format_detail_value(self, value):
        # Versione estesa usata nei dettagli espandibili dell'HTML.
        # Dict e liste vengono trasformati in JSON formattato.
        safe_value = self._make_json_safe(value)

        if isinstance(safe_value, (dict, list)):
            return json.dumps(safe_value, indent=2, ensure_ascii=False)

        return repr(safe_value)

    def _make_json_safe(self, value, depth=0):
        # Converte strutture Python comuni in dati serializzabili.
        # Il limite di profondita evita ricorsioni infinite o report ingestibili.
        if isinstance(value, (str, int, float, bool)) or value is None:
            return value

        if depth >= 6:
            return f"<{type(value).__name__}>"

        if isinstance(value, dict):
            return {
                str(key): self._make_json_safe(item, depth + 1)
                for key, item in value.items()
            }

        if isinstance(value, (list, tuple)):
            return [self._make_json_safe(item, depth + 1) for item in value]

        if isinstance(value, set):
            return sorted(self._make_json_safe(item, depth + 1) for item in value)

        return repr(value)

    def _find_loop(self, filename, function, line_no):
        # Collega una riga eseguita al loop sorgente che la contiene.
        # Se ci sono loop annidati, sceglie quello piu interno.
        loops = self._load_loops(filename)
        candidates = [
            loop
            for loop in loops
            if loop.function == function and loop.start <= line_no <= loop.end
        ]

        if not candidates:
            return None

        return min(candidates, key=lambda loop: loop.end - loop.start)

    def _load_loops(self, filename):
        # Analisi statica del file: con ast troviamo for/while e relativo range.
        # Questa informazione viene poi unita alla traccia dinamica.
        if filename in self.loop_cache:
            return self.loop_cache[filename]

        path = Path(filename)
        loops = []

        try:
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=filename)
        except OSError:
            self.loop_cache[filename] = loops
            return loops

        parents = {}

        for node in ast.walk(tree):
            for child in ast.iter_child_nodes(node):
                parents[child] = node

        for node in ast.walk(tree):
            if not isinstance(node, (ast.For, ast.While)):
                continue

            function = self._nearest_function_name(node, parents)

            if not function:
                continue

            source = linecache.getline(filename, node.lineno).strip()
            loops.append(
                LoopInfo(
                    filename=filename,
                    function=function,
                    start=node.lineno,
                    end=getattr(node, "end_lineno", node.lineno),
                    source=source,
                )
            )

        self.loop_cache[filename] = loops
        return loops

    def _nearest_function_name(self, node, parents):
        # Risale l'albero AST per associare un loop alla funzione/metodo
        # che lo contiene, includendo eventuali classi esterne.
        current = parents.get(node)
        function_name = None
        class_names = []

        while current is not None:
            if isinstance(current, (ast.FunctionDef, ast.AsyncFunctionDef)):
                if function_name is None:
                    function_name = current.name

            elif isinstance(current, ast.ClassDef):
                class_names.append(current.name)

            current = parents.get(current)

        if not function_name:
            return None

        if class_names:
            return ".".join(reversed(class_names)) + f".{function_name}"

        return function_name

    def _format_loop_block(self, header, iterations):
        # Crea il testo sintetico mostrato nel pannello dettagli.
        # L'idea e far capire quante iterazioni ci sono state e quali percorsi
        # interni sono stati presi, senza mostrare migliaia di righe.
        indent = "  " * header.depth
        lines = [
            f"{indent}LOOP line {header.loop.start} | {header.loop.source}",
            f"{indent}  function: {header.function}",
            f"{indent}  iterations: {len(iterations)}",
        ]
        samples = self._summarize_iterations(iterations)

        for sample in samples:
            if sample["kind"] == "iteration":
                lines.append(f"{indent}  ITERATION {sample['number']}")
                lines.append(f"{indent}    path: {sample['path']}")

                if sample["state"]:
                    lines.append(f"{indent}    state: {sample['state']}")

            else:
                lines.append(
                    f"{indent}  ITERATIONS {sample['start']}-{sample['end']}"
                    f" | repeated {sample['count']}x"
                )
                lines.append(f"{indent}    path: {sample['path']}")

        return lines

    def _collect_loop_iterations(self, start_index):
        # Raggruppa gli eventi di uno stesso loop in "iterazioni" logiche.
        # Ogni passaggio dalla riga header del loop marca l'inizio di una nuova
        # iterazione; l'ultima header serve solo come sentinella di uscita.
        header = self.events[start_index]
        loop = header.loop
        call_id = header.call_id
        header_key = (call_id, loop.start)
        headers = []
        index = start_index

        while index < len(self.events):
            event = self.events[index]

            if event.call_id == call_id and event.event_type in {"line", "return"}:
                if event.event_type == "return":
                    break

                if event.line < loop.start or event.line > loop.end:
                    break

            if event.is_loop_header and (event.call_id, event.loop.start) == header_key:
                headers.append(index)

            index += 1

        if len(headers) <= 2:
            return [], start_index + 1

        iterations = []

        for position, header_index in enumerate(headers[:-1]):
            end_index = headers[position + 1]
            iterations.append(self.events[header_index:end_index])

        return iterations, index

    def _summarize_iterations(self, iterations):
        # Se il loop e corto, mostra tutte le iterazioni.
        # Se e lungo, tiene alcune iterazioni iniziali/finali e comprime quelle
        # centrali con lo stesso percorso.
        raw = []

        for index, events in enumerate(iterations, start=1):
            signature = self._iteration_signature(events)
            state = self._iteration_state(events)
            raw.append({
                "number": index,
                "signature": signature,
                "path": " -> ".join(signature) if signature else "no nested calls",
                "state": state,
            })

        if len(raw) <= self.max_loop_samples * 2 + 1:
            return [{"kind": "iteration", **item} for item in raw]

        result = []
        head = raw[: self.max_loop_samples]
        tail = raw[-self.max_loop_samples :]
        middle = raw[self.max_loop_samples : -self.max_loop_samples]

        result.extend({"kind": "iteration", **item} for item in head)

        groups = []

        for item in middle:
            if groups and groups[-1]["signature"] == item["signature"]:
                groups[-1]["end"] = item["number"]
                groups[-1]["count"] += 1
            else:
                groups.append({
                    "signature": item["signature"],
                    "path": item["path"],
                    "start": item["number"],
                    "end": item["number"],
                    "count": 1,
                })

        for group in groups:
            result.append({"kind": "repeat", **group})

        result.extend({"kind": "iteration", **item} for item in tail)
        return result

    def _iteration_signature(self, events):
        # Firma sintetica di una iterazione: chiamate interne + prime branch.
        # Serve per capire se iterazioni diverse fanno davvero cose diverse.
        calls = []

        for event in events:
            if event.event_type == "call" and event.function not in calls:
                calls.append(event.function)

        branches = [
            f"line {event.line}"
            for event in events
            if event.event_type == "line" and event.code.startswith(("if ", "elif ", "else"))
        ]

        return calls + branches[:3]

    def _iteration_state(self, events):
        # Piccolo stato esplicativo per i loop della demo.
        # E volutamente semplice: mostra alcune variabili interessanti se esistono.
        interesting = ["item", "sku", "flag", "cleaned", "blocked", "weight"]

        for event in events:
            values = []

            for name in interesting:
                if name in event.locals:
                    values.append(f"{name}={event.locals[name]}")

            if values:
                return ", ".join(values[:4])

        return ""

    def write_html_diagram(self, path):
        # Punto di uscita del tracer: dagli eventi grezzi si passa a blocchi,
        # archi e stili, poi il renderer genera il documento HTML interattivo.
        self._ensure_parent(path)
        blocks, edges, function_names, class_defs = self._build_execution_blocks()
        document = render_html_document(blocks, edges, function_names, class_defs)
        Path(path).write_text(document, encoding="utf-8")

    def _build_execution_blocks(self):
        # Trasforma la lista piatta di TraceEvent in blocchi leggibili nel grafo.
        # Un blocco rappresenta un tratto consecutivo della stessa funzione,
        # spezzato quando il flusso entra/esce da altre funzioni.
        blocks = []
        edges = []
        function_names = []
        previous_id = None
        index = 0
        current_block = None

        while index < len(self.events):
            event = self.events[index]

            if event.event_type == "call":
                # Una call diventa un nuovo nodo del grafo.
                if current_block is not None:
                    current_block["calls"].append(event.function)

                block = self._start_segment_block(event, len(blocks) + 1)
                block["inputs"] = self._detail_items(event.args, event.args_detail)
                block["lines"].append(f"CALL {event.function}")
                blocks.append(block)

                if previous_id:
                    edges.append((previous_id, block["id"]))

                current_block = block
                previous_id = block["id"]
                self._remember_function(function_names, event.function)
                index += 1
                continue

            if current_block is None or current_block["call_id"] != event.call_id:
                # Se torniamo a una funzione chiamante, apriamo un nuovo blocco:
                # così nel grafo si vede chiaramente il "ritorno" del flusso.
                block = self._start_segment_block(event, len(blocks) + 1)
                blocks.append(block)

                if previous_id:
                    edges.append((previous_id, block["id"]))

                current_block = block
                previous_id = block["id"]

            if event.is_loop_header:
                iterations, next_index = self._collect_loop_iterations(index)

                if len(iterations) > 1:
                    # Loop realmente iterato: non duplichiamo ogni riga nel grafo,
                    # ma manteniamo evidenziate nel codice le righe attraversate.
                    loop_lines = self._format_loop_block(event, iterations)
                    executed_loop_lines = self._executed_loop_lines(event, iterations)
                    current_block["loops"].extend(line.strip() for line in loop_lines)
                    current_block["lines"].append(f"LINE {event.line} | {event.code}")
                    current_block["executed_lines"].append(event.line)
                    current_block["executed_lines"].extend(executed_loop_lines)
                    current_block["start_line"] = min(
                        current_block["start_line"],
                        event.line,
                        *executed_loop_lines,
                    )
                    current_block["end_line"] = max(
                        current_block["end_line"],
                        event.line,
                        *executed_loop_lines,
                    )
                    index = next_index
                    continue

            current_block["start_line"] = min(current_block["start_line"], event.line)
            current_block["end_line"] = max(current_block["end_line"], event.line)

            if event.event_type == "line":
                current_block["lines"].append(f"LINE {event.line} | {event.code}")
                current_block["executed_lines"].append(event.line)

            elif event.event_type == "return":
                current_block["return_value"] = str(event.return_value)
                current_block["return_lines"].append(event.line)
                current_block["return_detail"] = self._detail_item(
                    "return",
                    event.return_value,
                    event.return_value_detail,
                )
                current_block["lines"].append(f"RETURN {event.function}")

            elif event.event_type == "exception":
                current_block["exception"] = event.exception
                current_block["exception_lines"].append(event.line)
                current_block["lines"].append(f"EXCEPTION {event.exception}")

            self._remember_function(function_names, event.function)
            index += 1

        class_defs = self._function_class_defs(function_names)

        for block in blocks:
            block["code"] = self._function_code_lines(block)

        return blocks, edges, function_names, class_defs

    def _start_segment_block(self, event, number):
        # Struttura dati consumata dal renderer HTML.
        # Tenerla semplice rende facile aggiungere nuove sezioni nel viewer.
        return {
            "id": f"B{number}",
            "number": number,
            "call_id": event.call_id,
            "function": event.function,
            "file": self._short_file(event.filename),
            "filename": event.filename,
            "start_line": event.line,
            "end_line": event.line,
            "depth": event.depth,
            "inputs": [],
            "lines": [],
            "executed_lines": [],
            "return_lines": [],
            "exception_lines": [],
            "loops": [],
            "calls": [],
            "locals": [],
            "return_value": "",
            "return_detail": None,
            "exception": "",
        }

    def _executed_loop_lines(self, header, iterations):
        # Recupera le righe interne al loop davvero eseguite, così il codice
        # nel pannello destro evidenzia anche il corpo del loop.
        lines = []

        for iteration in iterations:
            for event in iteration:
                if event.event_type != "line":
                    continue

                if event.call_id != header.call_id:
                    continue

                if event.filename != header.filename:
                    continue

                if header.loop.start <= event.line <= header.loop.end:
                    lines.append(event.line)

        return sorted(set(lines))

    def _detail_items(self, previews, details):
        return [
            self._detail_item(name, previews[name], details.get(name, previews[name]))
            for name in previews
        ]

    def _detail_item(self, name, preview, detail):
        # Se il valore è lungo o multilinea il template lo renderizza espandibile.
        detail_text = "" if detail is None else str(detail)
        return {
            "name": name,
            "preview": str(preview),
            "detail": detail_text,
            "long": len(detail_text) > 220 or "\n" in detail_text,
        }

    def _function_code_lines(self, block):
        # Costruisce la vista sorgente: funzione completa + stato di ogni riga.
        # Il viewer usa status=idle/executed/return/exception per colorare il codice.
        filename = block.get("filename")

        if not filename:
            return []

        function_range = self._find_function_range(
            filename,
            block["function"],
            block["start_line"],
        )

        if function_range is None:
            return []

        start, end = function_range
        executed = set(block["executed_lines"])
        returns = set(block["return_lines"])
        exceptions = set(block["exception_lines"])
        code_lines = []
        source_lines = [
            linecache.getline(filename, line_no).rstrip("\n")
            for line_no in range(start, end + 1)
        ]

        for offset, line_no in enumerate(range(start, end + 1)):
            text = source_lines[offset]
            status = "idle"

            if line_no in executed:
                status = "executed"

            if line_no in returns:
                status = "return"

            if line_no in exceptions:
                status = "exception"

            code_lines.append({
                "number": line_no,
                "text": text,
                "status": status,
            })

        return code_lines

    def _find_function_range(self, filename, function, near_line):
        # Trova il range sorgente della funzione da mostrare nel pannello.
        # near_line disambigua funzioni/metodi con lo stesso nome in punti diversi.
        path = Path(filename)
        function_name = function.split(".")[-1]

        try:
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=filename)
        except OSError:
            return None

        matches = []

        for node in ast.walk(tree):
            if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue

            if node.name != function_name:
                continue

            end = getattr(node, "end_lineno", node.lineno)
            matches.append((node.lineno, end))

        if not matches:
            return None

        for start, end in matches:
            if start <= near_line <= end:
                return start, end

        return matches[0]

    def _short_file(self, filename):
        # Nel grafo mostriamo il path relativo al progetto,
        # piu utile del path assoluto.
        try:
            return str(Path(filename).resolve().relative_to(Path.cwd().resolve()))
        except ValueError:
            return Path(filename).name

    def _remember_function(self, function_names, function):
        if function not in function_names:
            function_names.append(function)

    def _function_class_defs(self, function_names):
        # Colori e pattern dei bordi: stesso colore per la stessa funzione,
        # pattern diverso quando la palette si ripete.
        palette = [
            ("#dbeafe", "#2563eb"),
            ("#dcfce7", "#16a34a"),
            ("#fef3c7", "#d97706"),
            ("#fce7f3", "#db2777"),
            ("#ede9fe", "#7c3aed"),
            ("#ccfbf1", "#0f766e"),
            ("#fee2e2", "#dc2626"),
            ("#e5e7eb", "#4b5563"),
        ]
        patterns = [
            ("solid", ""),
            ("dashed", "8 4"),
            ("dotted", "2 4"),
            ("dash-dot", "8 3 2 3"),
        ]
        styles = {}

        for index, function in enumerate(function_names):
            fill, stroke = palette[index % len(palette)]
            pattern_name, dasharray = patterns[(index // len(palette)) % len(patterns)]
            styles[function] = {
                "fill": fill,
                "stroke": stroke,
                "pattern": pattern_name,
                "dasharray": dasharray,
            }

        return {
            function: styles[function]
            for function in function_names
        }

    def _ensure_parent(self, path):
        parent = Path(path).parent

        if str(parent) and str(parent) != ".":
            parent.mkdir(parents=True, exist_ok=True)


def trace_run(
    func,
    *args,
    html_diagram_path=None,
    trace_roots=None,
    max_loop_samples=2,
    **kwargs,
):
    # API comoda che avvolge la funzione target con un TraceLogger
    # configurato e restituisce il risultato originale della funzione.
    roots = trace_roots or [Path.cwd()]
    logger = TraceLogger(
        trace_roots=roots,
        html_diagram_path=html_diagram_path,
        max_loop_samples=max_loop_samples,
    )
    return logger.run(func, *args, **kwargs)

