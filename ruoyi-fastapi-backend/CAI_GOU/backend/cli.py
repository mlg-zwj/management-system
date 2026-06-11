import typer

app = typer.Typer(help="Platform1 command line tools.")


@app.command()
def version() -> None:
    """打印后端版本号。"""
    typer.echo("platform1 0.1.0")
