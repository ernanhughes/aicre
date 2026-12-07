"""Canonical identity for the inference and evaluation configuration to be frozen."""

from airce.model_records import digest


def configuration_sha256(config):
    """Hash behavior-bearing config, excluding mutable review workflow status."""
    payload = {
        "shared": config["shared"],
        "frozen_artifacts": config["frozen_artifacts"],
        "models": config["models"],
    }
    return digest(payload)

