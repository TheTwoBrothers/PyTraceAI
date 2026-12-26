import asyncio
import sys
import json

from error_extractor import extract_error


original_loop_handler = None


def pytraceai_asyncio_handler(loop, context):

    if original_loop_handler is not None:
        original_loop_handler(loop, context)
    else:
        loop.default_exception_handler(context)

    exc_value = context.get("exception")

    if exc_value is None:
        return

    if isinstance(exc_value, (KeyboardInterrupt, SystemExit)):
        return

    try:
        error_data = extract_error(
            type(exc_value),
            exc_value,
            exc_value.__traceback__
        )

        task = context.get("task") or context.get("future")

        asyncio_data = {
            "execution_environment": "asyncio",
            "message": context.get("message"),
            "task_name": task.get_name() if task else None,
            "error": error_data
        }

        print("\n[PyTraceAI] Asyncio Exception Detected:")

        print(
            json.dumps(asyncio_data, indent=4),
            file=sys.stderr,
            flush=True
        )

    except Exception:
        pass


async def background_task():

    await asyncio.sleep(0.1)

    result = 10 / 0


async def main():

    global original_loop_handler

    loop = asyncio.get_running_loop()

    original_loop_handler = loop.get_exception_handler()

    loop.set_exception_handler(pytraceai_asyncio_handler)

    task = asyncio.create_task(
        background_task(),
        name="PyTraceAI-Async-Worker"
    )

    await asyncio.sleep(0.5)

    del task

    await asyncio.sleep(0.1)


asyncio.run(main())