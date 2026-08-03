"""Structural guards for the Docker artifacts."""

from pathlib import Path

REPO = Path(__file__).resolve().parents[1]


def test_compose_has_all_three_services():
    text = (REPO / "docker-compose.yml").read_text(encoding="utf-8")
    for service in ("pipeline:", "scheduler:", "dashboard:"):
        assert service in text, f"missing service {service}"
    assert "Dockerfile.scheduler" in text
    assert "./logs:/var/log/scheduler" in text
    assert "restart: unless-stopped" in text
    assert "required: false" in text


def test_compose_tags_pipeline_image():
    text = (REPO / "docker-compose.yml").read_text(encoding="utf-8")
    assert "image: gica-ml-pipeline:latest" in text


def test_scheduler_dockerfile_extensions_pipeline_image():
    text = (REPO / "Dockerfile.scheduler").read_text(encoding="utf-8")
    assert "FROM gica-ml-pipeline:latest" in text
    assert "cron" in text


def test_scheduler_dockerfile_copies_guard_script():
    # The base image ships only ml_pipeline/ and run.py — scripts/ is NOT in it.
    # cron runs /app/scripts/monthly_job.py, so the scheduler image must copy it in.
    text = (REPO / "Dockerfile.scheduler").read_text(encoding="utf-8")
    assert "COPY scripts/monthly_job.py /app/scripts/monthly_job.py" in text


def test_scheduler_entrypoint_targets_copied_script():
    entrypoint = (REPO / "scripts" / "scheduler_entrypoint.sh").read_text(encoding="utf-8")
    assert "/app/scripts/monthly_job.py" in entrypoint
    # The cron job must exist at the path the entrypoint installs.
    assert (REPO / "scripts" / "monthly_job.py").exists()


def test_shell_entrypoint_has_no_crlf():
    """CRLF in the cron entrypoint breaks the shebang and the crontab line."""
    raw = (REPO / "scripts" / "scheduler_entrypoint.sh").read_bytes()
    assert b"\r\n" not in raw
