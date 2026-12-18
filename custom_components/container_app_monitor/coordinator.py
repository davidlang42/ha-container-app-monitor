"""Background monitor worker for Container App Monitor."""
from __future__ import annotations

from datetime import timedelta
import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.event import async_track_time_interval

from .const import DEFAULT_SCAN_INTERVAL, DOMAIN
from .repairs import async_create_container_issue, async_remove_container_issue
from .supervisor_api import async_supervisor_get_json, has_supervisor_socket

_LOGGER = logging.getLogger(__name__)

class ContainerAppMonitorWorker:
    """Class to manage periodic background checking of container states via Supervisor API."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        """Initialize worker."""
        self.hass = hass
        self.entry = entry
        self._unsub_interval = None

    async def async_start(self) -> None:
        """Start periodic tracking."""
        await self._async_check_state()

        self._unsub_interval = async_track_time_interval(
            self.hass,
            self._handle_interval,
            timedelta(seconds=DEFAULT_SCAN_INTERVAL),
        )

    async def async_stop(self) -> None:
        """Stop periodic tracking."""
        if self._unsub_interval:
            self._unsub_interval()
            self._unsub_interval = None

    async def _handle_interval(self, _now) -> None:
        """Handle time interval callback."""
        await self._async_check_state()

    async def _async_check_state(self) -> None:
        """Fetch container status from Supervisor and handle issues."""
        app_name = self.entry.data.get("app_name")
        expected_state = self.entry.data.get("expected_state", "running")

        if not app_name:
            return

        is_running, friendly_name = await self._get_container_info(app_name)

        mismatch = (expected_state == "running" and not is_running) or \
                   (expected_state == "not running" and is_running)

        if mismatch:
            await async_create_container_issue(
                self.hass, self.entry.entry_id, app_name, friendly_name, expected_state
            )
        else:
            await async_remove_container_issue(self.hass, self.entry.entry_id)

    async def _get_container_info(self, app_name: str) -> tuple[bool, str]:
        """Query Supervisor API to check running state and friendly name of container add-on."""
        if not has_supervisor_socket():
            return True, app_name

        try:
            status, res_data = await async_supervisor_get_json(
                f"/addons/{app_name}/info", timeout=10
            )
            if status == 200:
                data = res_data.get("data", {})
                state = data.get("state")
                friendly_name = data.get("name", app_name)
                return (state == "started"), friendly_name
        except Exception as err:
            _LOGGER.error("Failed to check container state for %s: %s", app_name, err)

        return False, app_name