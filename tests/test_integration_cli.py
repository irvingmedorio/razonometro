"""Integration tests: CLI commands via Click CliRunner."""

from cc_eval.cli import main


class TestCLIStatic:
    """Test CLI with static tests (no API calls needed)."""

    def test_evaluate_static_mode(self, cli_runner, fake_openai_server, monkeypatch):
        monkeypatch.setenv("OPENAI_API_BASE", fake_openai_server)
        monkeypatch.setenv("OPENAI_API_KEY", "test-key")

        result = cli_runner.invoke(
            main,
            [
                "evaluate",
                "--model",
                "test-model",
                "--mode",
                "regex",
                "--level",
                "basic",
                "--static",
            ],
        )
        assert result.exit_code == 0
        assert "CC-Eval" in result.output
        assert "Tier" in result.output

    def test_evaluate_dynamic_with_seed(self, cli_runner, fake_openai_server, monkeypatch):
        monkeypatch.setenv("OPENAI_API_BASE", fake_openai_server)
        monkeypatch.setenv("OPENAI_API_KEY", "test-key")

        result = cli_runner.invoke(
            main,
            [
                "evaluate",
                "--model",
                "test-model",
                "--mode",
                "regex",
                "--level",
                "basic",
                "--dynamic",
                "--dynamic-count",
                "1",
                "--seed",
                "42",
            ],
        )
        assert result.exit_code == 0
        assert "Semilla: 42" in result.output
        assert "reproducible" in result.output

    def test_evaluate_dynamic_no_seed(self, cli_runner, fake_openai_server, monkeypatch):
        monkeypatch.setenv("OPENAI_API_BASE", fake_openai_server)
        monkeypatch.setenv("OPENAI_API_KEY", "test-key")

        result = cli_runner.invoke(
            main,
            [
                "evaluate",
                "--model",
                "test-model",
                "--mode",
                "regex",
                "--dynamic",
                "--dynamic-count",
                "1",
            ],
        )
        assert result.exit_code == 0
        assert "anti-memorización" in result.output


class TestCLIBadge:
    """Test badge command."""

    def test_badge_from_report(self, cli_runner, sample_report, tmp_path):
        report_path = tmp_path / "report.json"
        report_path.write_text(sample_report.model_dump_json(indent=2))

        result = cli_runner.invoke(main, ["badge", "--report", str(report_path)])
        assert result.exit_code == 0
        assert "Badge guardado" in result.output

    def test_badge_creates_svg(self, cli_runner, sample_report, tmp_path):
        report_path = tmp_path / "report.json"
        report_path.write_text(sample_report.model_dump_json(indent=2))

        import os

        old_cwd = os.getcwd()
        try:
            os.chdir(str(tmp_path))
            cli_runner.invoke(main, ["badge", "--report", str(report_path)])
            svg = tmp_path / "cc-badge.svg"
            assert svg.exists()
        finally:
            os.chdir(old_cwd)


class TestCLISubmit:
    """Test submit command."""

    def test_submit_instructions(self, cli_runner):
        result = cli_runner.invoke(main, ["submit"])
        assert result.exit_code == 0
        assert "fork" in result.output.lower()
        assert "Pull Request" in result.output


class TestCLIGroup:
    """Test CLI group."""

    def test_help(self, cli_runner):
        result = cli_runner.invoke(main, ["--help"])
        assert result.exit_code == 0
        assert "Razonometro" in result.output

    def test_evaluate_help(self, cli_runner):
        result = cli_runner.invoke(main, ["evaluate", "--help"])
        assert result.exit_code == 0
        assert "--model" in result.output
        assert "--mode" in result.output
        assert "--level" in result.output
