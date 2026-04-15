from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from pydantic import BaseModel


class Item(BaseModel):
    name: str
    price: float
    is_offer: bool | None = None


def create_app() -> FastAPI:
    app = FastAPI(title="desktopapp")

    @app.get("/", response_class=HTMLResponse)
    def read_root() -> str:
        return """
        <html>
            <head>
                <title>desktopapp</title>
                <style>
                    body {
                        font-family: sans-serif;
                        margin: 2rem;
                    }
                </style>
            </head>
            <body>
                <h1>Hello from desktopapp</h1>
                <p>FastAPI is running inside pywebview.</p>
            </body>
        </html>
        """

    @app.get("/health")
    def healthcheck() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/items/{item_id}")
    def read_item(item_id: int, q: str | None = None) -> dict[str, int | str | None]:
        return {"item_id": item_id, "q": q}

    @app.put("/items/{item_id}")
    def update_item(item_id: int, item: Item) -> dict[str, int | float | str]:
        return {
            "item_name": item.name,
            "item_id": item_id,
            "item_price": item.price,
        }

    return app


app = create_app()