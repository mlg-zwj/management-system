import typer

app = typer.Typer(help="Agent command line tools.")


@app.command()
def version() -> None:
    """打印后端版本号。"""
    typer.echo("agent 0.1.0")
