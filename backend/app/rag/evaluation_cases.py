DOCS = "https://docs.python.org/3.13/"

EXCEPTIONS = DOCS + "builtins/exceptions.html"
TUTORIAL_ERRORS = DOCS + "tutorial/errors.html"

EVALUATION_CASES = [
    {
        "name": "ZeroDivisionError",
        "query": "Why does Python raise ZeroDivisionError when dividing by zero?",
        "relevant_sources": [EXCEPTIONS, TUTORIAL_ERRORS]
    },
    {
        "name": "IndexError",
        "query": "Python IndexError list index out of range when accessing an element beyond list length",
        "relevant_sources": [EXCEPTIONS]
    },
    {
        "name": "KeyError",
        "query": "Python dictionary KeyError when accessing a missing dictionary key",
        "relevant_sources": [EXCEPTIONS]
    },
    {
        "name": "TypeError",
        "query": "Python TypeError unsupported operand types and invalid operations",
        "relevant_sources": [EXCEPTIONS]
    },
    {
        "name": "SyntaxError",
        "query": "Python SyntaxError invalid syntax and handling syntax errors",
        "relevant_sources": [EXCEPTIONS, TUTORIAL_ERRORS]
    },
    {
        "name": "Traceback",
        "query": "How to extract print and inspect Python exception stack tracebacks",
        "relevant_sources": [DOCS + "library/traceback.html"]
    },
    {
        "name": "Asyncio",
        "query": "Python asyncio coroutine tasks exceptions cancellation and task execution",
        "relevant_sources": [DOCS + "library/asyncio-task.html"]
    },
    {
        "name": "Threading",
        "query": "Python threading uncaught exceptions thread exception handling excepthook",
        "relevant_sources": [DOCS + "library/threading.html"]
    },
    {
        "name": "Pathlib",
        "query": "Python pathlib Path FileNotFoundError when opening or joining file paths",
        "relevant_sources": [DOCS + "library/pathlib.html"]
    },
    {
        "name": "Collections",
        "query": "Python collections deque defaultdict Counter container datatypes",
        "relevant_sources": [DOCS + "library/collections.html"]
    },
    {
        "name": "JSON",
        "query": "Python json JSONDecodeError expecting value when parsing a string",
        "relevant_sources": [DOCS + "library/json.html"]
    },
    {
        "name": "Logging",
        "query": "Python logging configure handlers and log exception messages",
        "relevant_sources": [DOCS + "library/logging.html"]
    },
    {
        "name": "Subprocess",
        "query": "Python subprocess CalledProcessError command returned non-zero exit status",
        "relevant_sources": [DOCS + "library/subprocess.html"]
    },
    {
        "name": "Futures",
        "query": "Python ThreadPoolExecutor future result raises exception from worker",
        "relevant_sources": [DOCS + "library/concurrent.futures.html"]
    }
]

# The first eight cases are the original benchmark.
BASELINE_COUNT = 8
