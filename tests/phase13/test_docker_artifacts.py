from __future__ import annotations

from pathlib import Path

import yaml


def test_docker_files_exist_and_have_expected_runtime_structure() -> None:
    root_dockerfile = Path("Dockerfile")
    root_dockerignore = Path(".dockerignore")
    dockerfile = Path("docker/Dockerfile")
    compose_file = Path("docker/docker-compose.yml")
    dockerignore = Path("docker/.dockerignore")

    assert root_dockerfile.exists()
    assert root_dockerignore.exists()
    assert dockerfile.exists()
    assert compose_file.exists()
    assert dockerignore.exists()

    dockerfile_text = dockerfile.read_text(encoding="utf-8")
    assert "FROM python:" in dockerfile_text
    assert "pip install -e ." in dockerfile_text
    assert 'CMD ["python", "scripts/run_local.py"]' in dockerfile_text

    compose = yaml.safe_load(compose_file.read_text(encoding="utf-8"))
    assert "services" in compose
    assert "app" in compose["services"]

    ignored = dockerignore.read_text(encoding="utf-8")
    assert ".git/" in ignored
    assert ".venv/" in ignored
    assert "__pycache__/" in ignored
