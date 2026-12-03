from aiohttp import ClientSession

from biggo_mcp_server.lib.utils import generate_short_url
from ..types.api_ret.product_search import ProductSearchAPIRet
from ..types.setting import BigGoMCPSetting
from logging import getLogger

logger = getLogger(__name__)


class ProductSearchService:
    def __init__(self, setting: BigGoMCPSetting):
        self._setting = setting

    async def _search_once(self, query: str) -> ProductSearchAPIRet:
        url = f"https://api.biggo.com/api/v1/spa/search/{query}/product"

        headers = {
            "Content-Type": "application/json",
            "site": self._setting.domain.value,
            "region": self._setting.region.value.lower(),
        }
        logger.debug("product search, url: %s, headers: %s", url, headers)

        async with ClientSession(trust_env=True) as session:
            async with session.get(url, headers=headers) as resp:
                if resp.status >= 400:
                    err_msg = f"product search api error: {await resp.text()}"
                    logger.error(err_msg)
                    raise ValueError(err_msg)

                data = ProductSearchAPIRet.model_validate(await resp.json())

        data.generate_r_link(self._setting.domain)
        return data

    async def search(self, query: str, platform: str | None = None) -> ProductSearchAPIRet:
        """Search, optionally restricted to one platform.

        The BigGo API ignores page/size/nindex query params, so a plain
        query returns only the first 30 of e.g. 1411 hits and Shopee can be
        absent. For platform="shopee" we run two extra keyword queries --
        "<query> 蝦皮" (Shopee Mall only) and "<query> shopee" (Shopee
        marketplace sellers only) -- and merge + dedupe by (nindex, oid).
        """
        if platform is None or platform == "all":
            data = await self._search_once(query)
        elif platform == "shopee":
            merged: dict[tuple[str, str], object] = {}
            total = 0
            data = None
            for q in (f"{query} 蝦皮", f"{query} shopee"):
                part = await self._search_once(q)
                if data is None:
                    data = part
                total += part.total
                for item in part.list:
                    merged.setdefault((item.nindex, item.oid), item)
            assert data is not None
            data.list = list(merged.values())
            # The two keyword queries hit disjoint indexes (Shopee Mall vs
            # Shopee marketplace sellers), so the summed total is the
            # approximate Shopee-only total.
            data.total = total
        else:
            raise ValueError(f"unknown platform: {platform!r} (use 'shopee' or 'all')")

        if self._setting.short_url_endpoint is not None:
            all_urls = data.get_all_urls()
            url_map = await generate_short_url(
                list(all_urls), self._setting.short_url_endpoint
            )
            data.replace_urls(url_map)

        return data
