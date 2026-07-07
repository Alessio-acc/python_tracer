# Python Trace Logger

Un piccolo tracer Python pensato per rendere piu leggibile il comportamento reale di un programma durante una singola esecuzione.

L'idea nasce da un problema pratico: quando un progetto ha molte funzioni, package diversi, branch, loop e strutture dati annidate, leggere il codice dall'inizio alla fine spesso non basta per capire quale percorso venga davvero eseguito con un certo input.

Questo progetto mostra un approccio semplice: usare `sys.settrace` per osservare una run, compattare gli eventi raccolti e generare un report HTML navigabile.

## Cosa contiene il repository

```text
.
|-- demo_app/                 # Applicazione demo distribuita su piu package
|-- trace_viewer/             # Renderer del report HTML
|-- trace_log.py              # Tracer principale
|-- demo_scenarios.py         # Input usati dagli scenari demo
|-- run_demo_no_tracer.py     # Demo senza tracer
|-- run_demo.py               # Demo con tracer e report HTML
|-- diagrams_html/            # Report HTML generati
|-- tracer_documentation.pdf  # Documentazione PDF
```

## Obiettivo

Il tracer non vuole sostituire il debugger.

Serve soprattutto quando si vuole:

- capire velocemente il percorso realmente eseguito da un input;
- orientarsi in codice distribuito su piu file e package;
- vedere chiamate, ritorni, loop e passaggi tra funzioni;
- produrre una documentazione leggibile anche dopo l'esecuzione;
- avere una mappa prima di entrare nel dettaglio con il debugger.

## Requisiti

Il progetto usa solo librerie standard Python per la parte applicativa.

Versione consigliata:

```bash
python --version
```

Testato con Python 3.12.

## Avvio rapido

Eseguire prima la demo senza tracer:

```bash
python run_demo_no_tracer.py
```

Questo comando esegue gli scenari e stampa solo il risultato finale:

```text
Scenario: happy_path_gold_mobile
  status: confirmed
  total: 208.84
  payment: approved
  fulfillment: ready
```

Eseguire poi la stessa demo con il tracer:

```bash
python run_demo.py
```

In questo caso il risultato business resta lo stesso, ma vengono generati anche i report HTML:

```text
html diagram: diagrams_html/happy_path_gold_mobile.html
```

Aprire uno dei file in `diagrams_html/` con il browser per esplorare il flusso.

## Differenza tra i due runner

Il runner senza tracer chiama direttamente la funzione applicativa:

```python
result = process_checkout(scenario)
```

Il runner con tracer usa gli stessi input e la stessa funzione, ma li passa a `trace_run`:

```python
result = trace_run(
    process_checkout,
    scenario,
    html_diagram_path=html_diagram_path,
    trace_roots=["demo_app"],
    max_loop_samples=2,
)
```

Questa e la differenza principale da osservare: il codice applicativo non deve conoscere il tracer.

## Come funziona ad alto livello

Il tracer:

1. installa una callback con `sys.settrace`;
2. ascolta eventi `call`, `line`, `return` ed `exception`;
3. filtra gli eventi ai soli path configurati con `trace_roots`;
4. registra funzione, file, riga, argomenti, variabili locali sintetizzate e valore di ritorno;
5. riconosce i loop tramite analisi AST del sorgente;
6. raggruppa eventi consecutivi in blocchi leggibili;
7. genera un report HTML interattivo.

Nel report HTML:

- il grafo mostra il percorso eseguito;
- i colori aiutano a distinguere le funzioni;
- i pattern dei bordi distinguono funzioni quando i colori si ripetono;
- i loop vengono compattati;
- il pannello di dettaglio mostra input, output e codice della funzione con righe eseguite evidenziate.

## Demo app

La cartella `demo_app/` contiene una piccola applicazione volutamente distribuita:

- `catalog`: espansione carrello, bundle e inventario;
- `customers`: profilo, segmentazione e rischio;
- `pricing`: sconti, tasse e totale ordine;
- `payment`: rischio pagamento e gateway fittizio;
- `fulfillment`: spedizione, digitale e notifiche.

La logica non rappresenta un dominio reale completo. Serve a creare un flusso con branch, loop, funzioni annidate e strutture dati abbastanza varie da rendere utile il report.

## Scenari disponibili

Gli input sono definiti in `demo_scenarios.py`:

- `happy_path_gold_mobile`
- `risky_customer_review`
- `mixed_cart_partial_fulfillment`

Ogni scenario attraversa parti diverse della demo app.

## Usare il tracer su altro codice

Esempio minimo:

```python
from trace_log import trace_run


def my_function(payload):
    return {"ok": True, "payload": payload}


result = trace_run(
    my_function,
    {"value": 123},
    html_diagram_path="diagrams_html/my_trace.html",
    trace_roots=["."],
)
```

Parametri utili:

- `html_diagram_path`: percorso del report HTML da generare;
- `trace_roots`: cartelle da tracciare, per evitare rumore da librerie esterne;
- `max_loop_samples`: numero massimo di iterazioni dettagliate da mantenere per loop;
- `max_value_len`: lunghezza massima delle preview dei valori.

## Cosa non fa

Questo tracer è volutamente semplice.

Non fa:

- profiling prestazionale accurato;
- tracing multi-thread completo;
- tracing distribuito tra processi diversi;
- sostituzione del debugger;
- ricostruzione di tutti i percorsi possibili del programma;
- analisi statica completa del codice.

Mostra il percorso di una singola esecuzione reale.

## Possibili evoluzioni

Alcune idee per miglioramenti futuri:

- confronto visuale tra due run diverse;
- filtri interattivi nel report HTML;
- ricerca testuale nei nodi del grafo;
- esportazione JSON degli eventi;
- gestione avanzata di async, thread e processi;
- integrazione con test automatici;
- viste aggregate per moduli, classi o use case;
- snapshot piu ricchi delle variabili locali.

## Materiale di supporto

Il repository include anche materiale pensato per presentare o studiare il tracer:

- `tracer_documentation.pdf`



Per provare la versione corrente usare:

```bash
python run_demo_no_tracer.py
python run_demo.py
```

## Autore

Alessio Mugnaini
