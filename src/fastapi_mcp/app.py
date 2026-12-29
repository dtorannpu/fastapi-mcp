import os
from itertools import count

from fastapi import FastAPI, HTTPException, status
from fastmcp.server.auth import RemoteAuthProvider
from fastmcp.server.auth.providers.auth0 import Auth0MCPProvider
from fastmcp.server.auth.providers.keycloak import KeycloakAuthProvider
from pydantic import BaseModel, Field

BASE_URL = "http://localhost:8000"


def create_auth_provider() -> RemoteAuthProvider:
    """環境変数 AUTH_PROVIDER (keycloak / auth0) に応じた認証プロバイダーを返す。"""
    provider = os.getenv("AUTH_PROVIDER", "keycloak").lower()
    if provider == "keycloak":
        return KeycloakAuthProvider(
            realm_url=os.getenv(
                "KEYCLOAK_REALM_URL", "http://localhost:18080/realms/sample"
            ),
            base_url=BASE_URL,
            # Recommended for production
            audience=os.getenv("KEYCLOAK_AUDIENCE", BASE_URL),
            required_scopes=["mcp"],
        )
    if provider == "auth0":
        domain = os.environ["AUTH0_DOMAIN"]
        return Auth0MCPProvider(
            config_url=f"https://{domain}/.well-known/openid-configuration",
            base_url=BASE_URL,
        )
    raise ValueError(f"Unknown AUTH_PROVIDER: {provider!r} (keycloak or auth0)")


app = FastAPI(title="fastapi-mcp sample API")
mcp = app.mcp(auth=create_auth_provider())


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
