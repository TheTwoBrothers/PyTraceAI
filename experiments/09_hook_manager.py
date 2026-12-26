import asyncio
import sys
import threading

from exception_hook_manager import ExceptionHookManager


manager = ExceptionHookManager()

original_sys_hook = sys.excepthook
original_thread_hook = threading.excepthook

manager.install()

installed_sys_hook = sys.excepthook
installed_thread_hook = threading.excepthook

manager.install()

print(
    "Main hook installation idempotent:",
    sys.excepthook is installed_sys_hook
)

print(
    "Thread hook installation idempotent:",
    threading.excepthook is installed_thread_hook
)


def background_task():
    return 10 / 0


t = threading.Thread(
    target=background_task,
    name="PyTraceAI-Worker"
)

t.start()
t.join()


async def async_task():
    await asyncio.sleep(0.1)
    return 10 / 0


async def test_asyncio():

    loop = asyncio.get_running_loop()

    original_loop_hook = loop.get_exception_handler()

    manager.install_asyncio(loop)
    manager.install_asyncio(loop)

    task = asyncio.create_task(
        async_task(),
        name="PyTraceAI-Async-Worker"
    )

    await asyncio.sleep(0.3)

    del task

    await asyncio.sleep(0.1)

    manager.uninstall()

    print(
        "Asyncio hook restored:",
        loop.get_exception_handler() is original_loop_hook
    )


asyncio.run(test_asyncio())


print(
    "Main hook restored:",
    sys.excepthook is original_sys_hook
)

print(
    "Thread hook restored:",
    threading.excepthook is original_thread_hook
)