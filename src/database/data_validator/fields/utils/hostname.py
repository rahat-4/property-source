from functools import lru_cache
import re
from ipaddress import (
    AddressValueError,
    IPv4Address,
    IPv4Network,
    IPv6Address,
    IPv6Network,
    NetmaskValueError,
)


class Hostname:
    @lru_cache
    def _port_regex(self):
        """Port validation regex."""
        return re.compile(
            r"^\:(6553[0-5]|655[0-2][0-9]|65[0-4][0-9]{2}|"
            + r"6[0-4][0-9]{3}|[1-5][0-9]{4}|[1-9][0-9]{0,3})$",
        )

    @lru_cache
    def _simple_hostname_regex(self):
        """Simple hostname validation regex."""
        # {0,59} because two characters are already matched at
        # the beginning and at the end, making the range {1, 61}
        return re.compile(r"^(?!-)[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,59}[a-zA-Z0-9])?(?<!-)$")

    def _domain(self, value: str, /, *, rfc_1034: bool = False, rfc_2782: bool = False):
        """Return whether or not given value is a valid domain."""
        if not value:
            return False
        try:
            return not re.search(r"\s", value) and re.match(
                # First character of the domain
                rf"^(?:[a-zA-Z0-9{'_'if rfc_2782 else ''}]"
                # Sub domain + hostname
                + r"(?:[a-zA-Z0-9-_]{0,61}[A-Za-z0-9])?\.)"
                # First 61 characters of the gTLD
                + r"+[A-Za-z0-9][A-Za-z0-9-_]{0,61}"
                # Last character of the gTLD
                + rf"[A-Za-z]{r'.$' if rfc_1034 else r'$'}",
                value.encode("idna").decode("utf-8"),
                re.IGNORECASE,
            )
        except UnicodeError:
            return False

    def _port_validator(self, value: str):
        """Returns host segment if port is valid."""
        if value.count("]:") == 1:
            # with ipv6
            host_seg, port_seg = value.rsplit(":", 1)
            if self._port_regex().match(f":{port_seg}"):
                return host_seg.lstrip("[").rstrip("]")

        if value.count(":") == 1:
            # with ipv4 or simple hostname
            host_seg, port_seg = value.rsplit(":", 1)
            if self._port_regex().match(f":{port_seg}"):
                return host_seg

        return None

    def ipv4(
        self,
        value: str,
        /,
        *,
        cidr: bool = True,
        strict: bool = False,
        host_bit: bool = True,
    ):
        """Returns whether a given value is a valid IPv4 address."""
        if not value:
            return False
        try:
            if cidr:
                if strict and value.count("/") != 1:
                    raise ValueError("IPv4 address was expected in CIDR notation")
                return IPv4Network(value, strict=not host_bit)
            return IPv4Address(value)
        except (ValueError, AddressValueError, NetmaskValueError):
            return False

    def ipv6(
        value: str, /, *, cidr: bool = True, strict: bool = False, host_bit: bool = True
    ):
        """Returns if a given value is a valid IPv6 address."""
        if not value:
            return False
        try:
            if cidr:
                if strict and value.count("/") != 1:
                    raise ValueError("IPv6 address was expected in CIDR notation")
                return IPv6Network(value, strict=not host_bit)
            return IPv6Address(value)
        except (ValueError, AddressValueError, NetmaskValueError):
            return False

    def _blacklist_whitelist(
        self,
        value: str,
        /,
        *,
        whitelist_domains: list = None,
        blacklist_domains: list = None,
    ):
        """Return whether or not given value is a valid hostname."""
        if not value:
            return False

        if whitelist_domains:
            for whitelist_domain in whitelist_domains:
                if value.endswith(whitelist_domain):
                    return True
        if blacklist_domains:
            for blacklist_domain in blacklist_domains:
                if value.endswith(blacklist_domain):
                    return False
        return True

    def __call__(
        self,
        value: str,
        /,
        *,
        whitelist_domains: list = None,
        blacklist_domains: list = None,
        skip_ipv6_addr: bool = False,
        skip_ipv4_addr: bool = False,
        may_have_port: bool = True,
        maybe_simple: bool = True,
        rfc_1034: bool = False,
        rfc_2782: bool = False,
    ):
        """Return whether or not given value is a valid hostname."""
        if not value:
            return False

        if may_have_port and (host_seg := self._port_validator(value)):
            domain = self._simple_hostname_regex().match(host_seg) or self._domain(
                host_seg, rfc_1034=rfc_1034, rfc_2782=rfc_2782
            )
            if isinstance(domain, re.Match):
                domain = domain.group()
            if not self._blacklist_whitelist(
                domain,
                whitelist_domains=whitelist_domains,
                blacklist_domains=blacklist_domains,
            ):
                return False
            return (
                (
                    self._simple_hostname_regex().match(host_seg)
                    if maybe_simple
                    else False
                )
                or self._domain(host_seg, rfc_1034=rfc_1034, rfc_2782=rfc_2782)
                or (False if skip_ipv4_addr else self.ipv4(host_seg, cidr=False))
                or (False if skip_ipv6_addr else self.ipv6(host_seg, cidr=False))
            )

        domain = self._simple_hostname_regex().match(value) or self._domain(
            value, rfc_1034=rfc_1034, rfc_2782=rfc_2782
        )
        if isinstance(domain, re.Match):
            domain = domain.group()
        if not self._blacklist_whitelist(
            domain,
            whitelist_domains=whitelist_domains,
            blacklist_domains=blacklist_domains,
        ):
            return False
        return (
            (self._simple_hostname_regex().match(value) if maybe_simple else False)
            or self._domain(value, rfc_1034=rfc_1034, rfc_2782=rfc_2782)
            or (False if skip_ipv4_addr else self.ipv4(value, cidr=False))
            or (False if skip_ipv6_addr else self.ipv6(value, cidr=False))
        )
