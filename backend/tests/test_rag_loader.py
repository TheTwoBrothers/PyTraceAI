from app.rag.loader import parse_documentation_page


def test_parse_documentation_page():
    html = """
    <html>
        <head>
            <title>Python Errors</title>
        </head>
        <body>
            <nav>Navigation content</nav>
            <main>
                <h1>Errors and Exceptions</h1>
                <p>Python raises exceptions during execution.</p>
            </main>
            <script>ignore_this()</script>
        </body>
    </html>
    """

    page = parse_documentation_page(
        html,
        "https://docs.python.org/example.html"
    )

    assert page.title == "Python Errors"
    assert "Errors and Exceptions" in page.text
    assert "Python raises exceptions" in page.text
    assert "Navigation content" not in page.text
    assert "ignore_this" not in page.text