"""Direct retrieval is opt-in and restricted to explicitly trusted public origins."""
import asyncio
import ipaddress

import httpx
from pydantic import BaseModel, HttpUrl


class FetchInput(BaseModel):
    url: HttpUrl


async def fetch_text(request: FetchInput, trusted_origins: dict[str, str]) -> str:
    """Connect to an administrator-pinned public address and verify TLS for the hostname."""
    url = request.url
    host = url.host
    if (not host or url.scheme != "https" or url.port not in (None, 443)
            or url.username or url.password or host not in trusted_origins):
        raise ValueError("URL is outside the configured public HTTPS origins")
    address = ipaddress.ip_address(trusted_origins[host])
    if not address.is_global or address.is_multicast:
        raise ValueError("Origin must have a public unicast address")
    async with asyncio.timeout(8):
        async with httpx.AsyncClient(trust_env=False, follow_redirects=False) as client:
            target = httpx.URL(str(url)).copy_with(host=str(address))
            async with client.stream("GET", target, headers={"Host": host},
                                     extensions={"sni_hostname": host}) as response:
                response.raise_for_status()
                if not response.headers.get("content-type", "").startswith("text/plain"):
                    raise ValueError("Only plain text is accepted")
                data = bytearray()
                async for chunk in response.aiter_bytes(chunk_size=8192):
                    data.extend(chunk)
                    if len(data) > 128_000:
                        raise ValueError("Content exceeds the size limit")
    return data.decode("utf-8", errors="replace")
