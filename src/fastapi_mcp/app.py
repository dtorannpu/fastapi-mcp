from itertools import count

from fastapi import FastAPI, HTTPException, status
from pydantic import BaseModel, Field

app = FastAPI(title="fastapi-mcp sample API")
mcp = app.mcp()


class ItemCreate(BaseModel):
    name: str = Field(min_length=1)
    price: int = Field(ge=0)


class Item(ItemCreate):
    id: int


# サンプル用のインメモリ保存(再起動すると消える)
items: dict[int, Item] = {}
next_id = count(1)


@mcp.tool
@app.get("/items")
def list_items() -> list[Item]:
    return list(items.values())


@mcp.tool
@app.post("/items", status_code=status.HTTP_201_CREATED)
def create_item(body: ItemCreate) -> Item:
    item = Item(id=next(next_id), **body.model_dump())
    items[item.id] = item
    return item


@mcp.tool
@app.get("/items/{item_id}")
def get_item(item_id: int) -> Item:
    if item_id not in items:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Item not found")
    return items[item_id]


@mcp.tool
@app.delete("/items/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_item(item_id: int) -> None:
    if items.pop(item_id, None) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Item not found")
