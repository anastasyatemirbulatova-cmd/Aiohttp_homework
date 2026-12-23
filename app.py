import datetime
import json
from functools import partial

from aiohttp import web
from sqlalchemy import DateTime, String, Text, func, select
from sqlalchemy.ext.asyncio import AsyncAttrs, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

DSN = "sqlite+aiosqlite:///ads.db"
engine = create_async_engine(DSN)
Session = async_sessionmaker(engine, expire_on_commit=False)

dumps = partial(json.dumps, ensure_ascii=False)
json_response = partial(web.json_response, dumps=dumps)


class Base(AsyncAttrs, DeclarativeBase):
    pass


class Advertisement(Base):
    __tablename__ = "advertisements"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[str] = mapped_column(Text, default="")
    owner: Mapped[str] = mapped_column(String(100), nullable=False)
    created_at: Mapped[datetime.datetime] = mapped_column(
        DateTime, server_default=func.now()
    )

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "title": self.title,
            "description": self.description,
            "owner": self.owner,
            "created_at": self.created_at.isoformat(),
        }


def http_error(error_class, message):
    return error_class(
        text=dumps({"error": message}), content_type="application/json"
    )


@web.middleware
async def session_middleware(request: web.Request, handler):
    async with Session() as session:
        request["session"] = session
        return await handler(request)


async def init_orm(app: web.Application):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    await engine.dispose()


async def get_ad(session, ad_id: int) -> Advertisement:
    ad = await session.get(Advertisement, ad_id)
    if ad is None:
        raise http_error(web.HTTPNotFound, "advertisement not found")
    return ad


async def read_json(request: web.Request) -> dict:
    try:
        data = await request.json()
    except Exception:
        raise http_error(web.HTTPBadRequest, "invalid json")
    if not isinstance(data, dict):
        raise http_error(web.HTTPBadRequest, "json object expected")
    return data


ALLOWED = {"title", "description", "owner"}


class AdView(web.View):
    @property
    def session(self):
        return self.request["session"]

    @property
    def ad_id(self) -> int:
        return int(self.request.match_info["ad_id"])

    async def get(self):
        ad = await get_ad(self.session, self.ad_id)
        return json_response(ad.to_dict())

    async def patch(self):
        data = await read_json(self.request)
        unknown = set(data) - ALLOWED
        if unknown:
            raise http_error(web.HTTPBadRequest, f"unknown fields: {sorted(unknown)}")
        ad = await get_ad(self.session, self.ad_id)
        for key, value in data.items():
            if key in ("title", "owner") and not value:
                raise http_error(web.HTTPBadRequest, f"{key} must not be empty")
            setattr(ad, key, value)
        await self.session.commit()
        return json_response(ad.to_dict())

    async def delete(self):
        ad = await get_ad(self.session, self.ad_id)
        await self.session.delete(ad)
        await self.session.commit()
        return json_response({"status": "deleted"})


class AdListView(web.View):
    async def get(self):
        session = self.request["session"]
        result = await session.scalars(select(Advertisement).order_by(Advertisement.id))
        return json_response([ad.to_dict() for ad in result])

    async def post(self):
        data = await read_json(self.request)
        if not data.get("title") or not data.get("owner"):
            raise http_error(web.HTTPBadRequest, "title and owner are required")
        unknown = set(data) - ALLOWED
        if unknown:
            raise http_error(web.HTTPBadRequest, f"unknown fields: {sorted(unknown)}")
        session = self.request["session"]
        ad = Advertisement(**data)
        session.add(ad)
        await session.commit()
        await session.refresh(ad)
        return json_response(ad.to_dict(), status=201)


def create_app() -> web.Application:
    app = web.Application(middlewares=[session_middleware])
    app.cleanup_ctx.append(init_orm)
    app.add_routes(
        [
            web.get("/ads", AdListView),
            web.post("/ads", AdListView),
            web.get(r"/ads/{ad_id:\d+}", AdView),
            web.patch(r"/ads/{ad_id:\d+}", AdView),
            web.delete(r"/ads/{ad_id:\d+}", AdView),
        ]
    )
    return app


if __name__ == "__main__":
    web.run_app(create_app(), port=8080)
