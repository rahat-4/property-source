from abc import abstractmethod, ABCMeta
import asyncio
import re
from functools import lru_cache
from urllib.parse import parse_qs, unquote, urlsplit

from src.utils.error_handlers.validations import ValidationError

from .fields.utils.hostname import Hostname

EMPTY_VALUES = (None, "", [], (), {})


class BaseValidator(metaclass=ABCMeta):
    def __init__(self, error=None, warning=None, *args, **kwargs):
        self.error = error if error else []
        self.warning = warning if warning else []
        self.kwargs = kwargs

    async def __call__(self, value, *args, **kwargs):
        self.error = []  # Clear errors list
        self.warning = []  # Clear warnings list
        await self.validate(value)
        if self.error:
            raise ValidationError(self.error, **self.kwargs)
        return value

    @abstractmethod
    async def validate(self, value):
        return [], []

    async def __format_message(self, message, params):
        if isinstance(message, list):
            tasks = [self.__format_message(msg, params) for msg in message]
            return await asyncio.gather(*tasks)
        elif isinstance(message, dict):
            tasks = {
                key: [self.__format_message(msg, params) for msg in value]
                for key, value in message.items()
            }
            return {key: await asyncio.gather(*value) for key, value in tasks.items()}
        elif isinstance(message, str):
            return await self.replace_placeholders(message, **params)
        elif isinstance(message, ValidationError):
            return await message.serialize()

    async def error_message(self):
        return await self.__format_message(self.error, self.kwargs)

    async def warning_message(self):
        return await self.__format_message(self.warning, self.kwargs)


class Length(BaseValidator):
    def __init__(
        self,
        max: int = None,
        min: int = None,
        error: list = None,
        warning: list = None,
        *args,
        **kwargs,
    ):
        super().__init__(error, warning, *args, **kwargs)
        self.max_length = max
        self.min_length = min

    async def validate(self, value):
        if value is None:
            return
        if self.max_length and len(value) > self.max_length:
            message = "${value}$ is too long. Maximum length is ${max_length}$."
            self.error.append(
                ValidationError(
                    message, params={"value": value, "max_length": self.max_length}
                )
            )
        if self.min_length and len(value) < self.min_length:
            message = "${value}$ is too Short. Minimum length is ${min_length}$."
            self.error.append(
                ValidationError(
                    message, params={"value": value, "min_length": self.min_length}
                )
            )
        self.message = "Invalid length."


class Range(BaseValidator):
    def __init__(
        self,
        max: int = None,
        min: int = None,
        error: list = None,
        warning: list = None,
        *args,
        **kwargs,
    ):
        super().__init__(error, warning, *args, **kwargs)
        self.max = max
        self.min = min

    async def validate(self, value):
        if self.max is not None and value > self.max:
            message = "${value}$ is too large. Maximum value is ${max}$."
            self.error.append(
                ValidationError(message, params={"value": value, "max": self.max})
            )
        if self.min is not None and value < self.min:
            message = "${value}$ is too small. Minimum value is ${min}$."
            self.error.append(
                ValidationError(message, params={"value": value, "min": self.min})
            )


class Regex(BaseValidator):
    def __init__(self, regex, error: list = None, warning=None, *args, **kwargs):
        super().__init__(error, warning)
        self.regex = regex
        self.kwargs = kwargs

    def validate(self, value):
        if not bool(re.match(self.regex, value)):
            self.error.append(
                "{} does not conform to the required pattern or format.".format(
                    **self.kwargs
                )
            )
        if self.error:
            return self.error


class Url(BaseValidator):
    @lru_cache
    def _username_regex(self):
        return re.compile(
            # dot-atom
            r"(^[-!#$%&'*+/=?^_`{}|~0-9A-Z]+(\.[-!#$%&'*+/=?^_`{}|~0-9A-Z]+)*$"
            # non-quoted-string
            + r"|^([\001-\010\013\014\016-\037!#-\[\]-\177]|\\[\001-\011\013\014\016-\177])*$)",
            re.IGNORECASE,
        )

    @lru_cache
    def _path_regex(self):
        return re.compile(
            # allowed symbols
            r"^[\/a-zA-Z0-9\-\.\_\~\!\$\&\'\(\)\*\+\,\;\=\:\@\%"
            # emoticons / emoji
            + r"\U0001F600-\U0001F64F"
            # multilingual unicode ranges
            + r"\u00A0-\uD7FF\uF900-\uFDCF\uFDF0-\uFFEF]+$",
            re.IGNORECASE,
        )

    def _validate_scheme(self, value: str):
        """Validate scheme."""
        # More schemes will be considered later.
        return (
            value
            in {"ftp", "ftps", "git", "http", "https", "rtsp", "sftp", "ssh", "telnet"}
            if value
            else False
        )

    def _confirm_ipv6_skip(self, value: str, skip_ipv6_addr: bool):
        """Confirm skip IPv6 check."""
        return skip_ipv6_addr or value.count(":") < 2 or not value.startswith("[")

    def _validate_auth_segment(self, value: str):
        """Validate authentication segment."""
        if not value:
            return True
        if (colon_count := value.count(":")) > 1:
            # everything before @ is then considered as a username
            # this is a bad practice, but syntactically valid URL
            return self._username_regex().match(unquote(value))
        if colon_count < 1:
            return self._username_regex().match(value)
        username, password = value.rsplit(":", 1)
        return self._username_regex().match(username) and all(
            char_to_avoid not in password for char_to_avoid in ("/", "?", "#", "@")
        )

    def _validate_netloc(
        self,
        value: str,
        skip_ipv6_addr: bool,
        skip_ipv4_addr: bool,
        may_have_port: bool,
        simple_host: bool,
        rfc_1034: bool,
        rfc_2782: bool,
        whitelist_domains: list = None,
        blacklist_domains: list = None,
    ):
        """Validate netloc."""
        if not value or value.count("@") > 1:
            return False
        if value.count("@") < 1:
            return Hostname()(
                (
                    value
                    if self._confirm_ipv6_skip(value, skip_ipv6_addr) or "]:" in value
                    else value.lstrip("[").replace("]", "", 1)
                ),
                blacklist_domains=blacklist_domains,
                whitelist_domains=whitelist_domains,
                skip_ipv6_addr=self._confirm_ipv6_skip(value, skip_ipv6_addr),
                skip_ipv4_addr=skip_ipv4_addr,
                may_have_port=may_have_port,
                maybe_simple=simple_host,
                rfc_1034=rfc_1034,
                rfc_2782=rfc_2782,
            )
        basic_auth, host = value.rsplit("@", 1)
        return Hostname()(
            (
                host
                if self._confirm_ipv6_skip(host, skip_ipv6_addr) or "]:" in value
                else host.lstrip("[").replace("]", "", 1)
            ),
            blacklist_domains=blacklist_domains,
            whitelist_domains=whitelist_domains,
            skip_ipv6_addr=self._confirm_ipv6_skip(host, skip_ipv6_addr),
            skip_ipv4_addr=skip_ipv4_addr,
            may_have_port=may_have_port,
            maybe_simple=simple_host,
            rfc_1034=rfc_1034,
            rfc_2782=rfc_2782,
        ) and self._validate_auth_segment(basic_auth)

    def _validate_optionals(
        self, path: str, query: str, fragment: str, strict_query: bool
    ):
        """Validate path query and fragments."""
        optional_segments = True
        if path:
            optional_segments &= bool(self._path_regex().match(path))
        if query and parse_qs(query, strict_parsing=strict_query):
            optional_segments &= True
        if fragment:
            # See RFC3986 Section 3.5 Fragment for allowed characters
            optional_segments &= bool(
                re.fullmatch(r"[0-9a-zA-Z?/:@\-._~%!$&'()*+,;=]*", fragment)
            )
        return optional_segments

    async def validate(
        self,
        value: str,
        /,
        *,
        whitelist_domains: list = None,
        blacklist_domains: list = None,
        skip_ipv6_addr: bool = False,
        skip_ipv4_addr: bool = False,
        may_have_port: bool = True,
        simple_host: bool = False,
        strict_query: bool = True,
        rfc_1034: bool = False,
        rfc_2782: bool = False,
    ):
        """Validate URL."""
        if not value or re.search(r"\s", value):
            # url must not contain any white
            # spaces, they must be encoded
            return False

        try:
            scheme, netloc, path, query, fragment = urlsplit(value)
        except ValueError:
            return False

        valid = (
            self._validate_scheme(scheme)
            and self._validate_netloc(
                netloc,
                skip_ipv6_addr,
                skip_ipv4_addr,
                may_have_port,
                simple_host,
                rfc_1034,
                rfc_2782,
                whitelist_domains=whitelist_domains,
                blacklist_domains=blacklist_domains,
            )
            and self._validate_optionals(path, query, fragment, strict_query)
        )

        if not valid:
            message = "${value}$ is not a valid url."
            self.error.append(ValidationError(message, params={"value": value}))

        if self.error:
            return self.error


class Email(BaseValidator):
    async def validate(
        self,
        value: str,
        /,
        *,
        whitelist_domains: list = None,
        blacklist_domains: list = None,
        ipv6_address: bool = False,
        ipv4_address: bool = False,
        simple_host: bool = False,
        rfc_1034: bool = False,
        rfc_2782: bool = False,
    ):
        """Validate an email address."""
        if not value or value.count("@") != 1:
            return False

        username_part, domain_part = value.rsplit("@", 1)

        if len(username_part) > 64 or len(domain_part) > 253:
            # ref: RFC 1034 and 5231
            return False

        if ipv6_address or ipv4_address:
            if domain_part.startswith("[") and domain_part.endswith("]"):
                # ref: RFC 5321
                domain_part = domain_part.lstrip("[").rstrip("]")
            else:
                return False

        valid = (
            bool(
                Hostname()(
                    domain_part,
                    whitelist_domains=whitelist_domains,
                    blacklist_domains=blacklist_domains,
                    skip_ipv6_addr=not ipv6_address,
                    skip_ipv4_addr=not ipv4_address,
                    may_have_port=False,
                    maybe_simple=simple_host,
                    rfc_1034=rfc_1034,
                    rfc_2782=rfc_2782,
                )
            )
            if re.match(
                # dot-atom
                r"(^[-!#$%&'*+/=?^_`{}|~0-9A-Z]+(\.[-!#$%&'*+/=?^_`{}|~0-9A-Z]+)*$"
                # quoted-string
                + r'|^"([\001-\010\013\014\016-\037!#-\[\]-\177]|\\[\001-\011\013\014\016-\177])*"$)',
                username_part,
                re.IGNORECASE,
            )
            else False
        )
        if not valid:
            message = f"{value} is not a valid email."
            self.error.append(ValidationError(message))
        if self.error:
            return self.error


class Choices(BaseValidator):
    def __init__(
        self,
        options=None,
        max_item: int = None,
        min_item: int = None,
        error: list = None,
        warning: list = None,
        *args,
        **kwargs,
    ):
        super().__init__(error, warning, *args, **kwargs)
        self.max_item = max_item
        self.min_item = min_item
        self.options = options or []

    async def validate(self, field, value):
        if value is None:
            return
        if self.max_item and len(value) > self.max_item:
            message = "Too many items. Maximum items is ${max_item}$."
            self.error.append(ValidationError(message))
        if self.min_item and len(value) < self.min_item:
            message = "Too few items. Minimum items is ${min_item}$."
            self.error.append(ValidationError(message))
        for item in value:
            validate, error = await field.validate(item)
            if error:
                self.error.append(error)
            if item not in self.options:
                message = "${item}$ is not a valid choice."
                self.error.append(ValidationError(message, params={"item": item}))
        if self.error:
            return self.error
