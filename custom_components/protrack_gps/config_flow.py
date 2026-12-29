"""Config and options flows for Protrack GPS."""

from __future__ import annotations

from collections.abc import Mapping
import logging
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlow,
)
from homeassistant.const import CONF_PASSWORD, CONF_USERNAME
from homeassistant.core import callback
from homeassistant.helpers import selector
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import APIError, ProtrackClient, md5
from .const import (
    CONF_ACCOUNT,
    CONF_DEVICES,
    CONF_PASSWORD_HASH,
    CONF_SCAN_INTERVAL,
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
    MAX_SCAN_INTERVAL,
    MIN_SCAN_INTERVAL,
)

_LOGGER = logging.getLogger(__name__)


def _map_api_error(err: APIError) -> str:
    """Map an APIError to a config flow error translation key."""
    if err.code == 20001:
        return "invalid_auth"
    if err.code == 10007:
        return "permission_denied"
    if err.code == 10016:
        return "account_blocked"
    return "cannot_connect"


def _device_choices(devices: dict[str, dict[str, str]]) -> list[dict[str, str]]:
    """Build SelectSelector option dicts for available trackers."""
    return [
        {
            "value": imei,
            "label": f"{info['name']} ({info['model']}, …{imei[-4:]})",
        }
        for imei, info in devices.items()
    ]


class ProtrackConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Protrack GPS."""

    VERSION = 1

    def __init__(self) -> None:
        """Initialize the config flow."""
        self._account: str = ""
        self._password_hash: str = ""
        self._devices: dict[str, dict[str, str]] = {}

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Handle the initial credentials step."""
        errors: dict[str, str] = {}
        if user_input is not None:
            account = user_input[CONF_USERNAME].strip()
            await self.async_set_unique_id(account.casefold())
            self._abort_if_unique_id_configured()

            password_hash = md5(user_input[CONF_PASSWORD])
            client = ProtrackClient(
                async_get_clientsession(self.hass),
                account,
                password_hash,
            )
            try:
                devices = await client.devices()
            except APIError as err:
                errors["base"] = _map_api_error(err)
            except Exception:  # noqa: BLE001
                _LOGGER.exception("Unexpected error connecting to Protrack GPS")
                errors["base"] = "unknown"
            else:
                if not devices:
                    return self.async_abort(reason="no_devices")
                self._account = account
                self._password_hash = password_hash
                self._devices = devices
                return await self.async_step_select()

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_USERNAME): str,
                    vol.Required(CONF_PASSWORD): selector.TextSelector(
                        selector.TextSelectorConfig(
                            type=selector.TextSelectorType.PASSWORD
                        )
                    ),
                }
            ),
            errors=errors,
        )

    async def async_step_select(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Handle tracker selection."""
        errors: dict[str, str] = {}
        if user_input is not None:
            ids = user_input[CONF_DEVICES]
            if ids and all(imei in self._devices for imei in ids):
                return self.async_create_entry(
                    title=f"Protrack GPS ({self._account})",
                    data={
                        CONF_ACCOUNT: self._account,
                        CONF_PASSWORD_HASH: self._password_hash,
                        CONF_DEVICES: {imei: self._devices[imei] for imei in ids},
                    },
                )
            errors["base"] = "select_devices"

        return self.async_show_form(
            step_id="select",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_DEVICES): selector.SelectSelector(
                        selector.SelectSelectorConfig(
                            options=_device_choices(self._devices),
                            multiple=True,
                        )
                    )
                }
            ),
            errors=errors,
        )

    async def async_step_reauth(
        self, entry_data: Mapping[str, Any]
    ) -> ConfigFlowResult:
        """Handle reauthentication when credentials become invalid."""
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Confirm reauthentication with updated password."""
        errors: dict[str, str] = {}
        reauth_entry = self._get_reauth_entry()
        account = reauth_entry.data[CONF_ACCOUNT]

        if user_input is not None:
            password_hash = md5(user_input[CONF_PASSWORD])
            client = ProtrackClient(
                async_get_clientsession(self.hass),
                account,
                password_hash,
            )
            try:
                await client.devices()
            except APIError as err:
                errors["base"] = _map_api_error(err)
            except Exception:  # noqa: BLE001
                _LOGGER.exception("Unexpected error during Protrack GPS reauth")
                errors["base"] = "unknown"
            else:
                return self.async_update_reload_and_abort(
                    reauth_entry,
                    data_updates={CONF_PASSWORD_HASH: password_hash},
                )

        return self.async_show_form(
            step_id="reauth_confirm",
            description_placeholders={"account": account},
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_PASSWORD): selector.TextSelector(
                        selector.TextSelectorConfig(
                            type=selector.TextSelectorType.PASSWORD
                        )
                    )
                }
            ),
            errors=errors,
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        """Return the options flow handler."""
        return ProtrackOptionsFlow()


class ProtrackOptionsFlow(OptionsFlow):
    """Handle options flow for Protrack GPS."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Manage tracked devices."""
        errors: dict[str, str] = {}
        current_devices: dict[str, dict[str, str]] = dict(
            self.config_entry.data.get(CONF_DEVICES, {})
        )
        available_devices = dict(current_devices)

        client = ProtrackClient(
            async_get_clientsession(self.hass),
            self.config_entry.data[CONF_ACCOUNT],
            self.config_entry.data[CONF_PASSWORD_HASH],
        )
        try:
            fetched = await client.devices()
            if fetched:
                available_devices.update(fetched)
        except APIError as err:
            if err.is_auth_error:
                errors["base"] = _map_api_error(err)
            else:
                _LOGGER.debug("Could not refresh tracker list in options flow: %s", err)

        if user_input is not None and not errors:
            selected_ids = user_input.get(CONF_DEVICES, [])
            if not selected_ids or not all(
                imei in available_devices for imei in selected_ids
            ):
                errors["base"] = "select_devices"
            else:
                new_data = dict(self.config_entry.data)
                new_data[CONF_DEVICES] = {
                    imei: available_devices[imei] for imei in selected_ids
                }
                self.hass.config_entries.async_update_entry(
                    self.config_entry, data=new_data
                )
                scan_interval = int(
                    user_input.get(
                        CONF_SCAN_INTERVAL,
                        self.config_entry.options.get(
                            CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL
                        ),
                    )
                )
                return self.async_create_entry(
                    title="",
                    data={CONF_SCAN_INTERVAL: scan_interval},
                )

        default_selected = [
            imei for imei in current_devices if imei in available_devices
        ]
        current_interval = int(
            self.config_entry.options.get(
                CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL
            )
        )

        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema(
                {
                    vol.Required(
                        CONF_DEVICES, default=default_selected
                    ): selector.SelectSelector(
                        selector.SelectSelectorConfig(
                            options=_device_choices(available_devices),
                            multiple=True,
                        )
                    ),
                    vol.Required(
                        CONF_SCAN_INTERVAL, default=current_interval
                    ): selector.NumberSelector(
                        selector.NumberSelectorConfig(
                            min=MIN_SCAN_INTERVAL,
                            max=MAX_SCAN_INTERVAL,
                            step=1,
                            unit_of_measurement="s",
                            mode=selector.NumberSelectorMode.BOX,
                        )
                    ),
                }
            ),
            errors=errors,
        )
