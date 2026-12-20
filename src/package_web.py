"""Build the standalone Streamlit source bundle with python -m src.package_web."""

from zipfile import ZIP_DEFLATED, ZipFile

from src.config import AGG_DIR, REPORTS_DIR, ROOT
from src.etl.web_aggregates import RESULTS

PACKAGES = {
    "numpy",
    "pandas",
    "pyarrow",
    "openpyxl",
    "scipy",
    "scikit-learn",
    "xgboost",
    "plotly",
    "streamlit",
    "matplotlib",
}
TABLES = {
    "overview_monthly",
    "time_light",
    "map_grid",
    "map_districts",
    "road_factors",
    "casualty_factors",
    "road_pairs",
    "casualty_pairs",
    "scenario",
    "review_capacity",
    "research_rq4_periods",
    *("research_" + name for name in RESULTS),
}


def build(output):
    files = [
        ROOT / path
        for path in (
            ".streamlit/config.toml",
            "app/Home.py",
            "docs/causal/dag.png",
            "src/__init__.py",
            "src/config.py",
            "src/analysis/__init__.py",
            "src/analysis/exploration.py",
            "src/analysis/metrics.py",
            "src/analysis/scenario.py",
            "src/analysis/rq3_xgboost.py",
            "src/analysis/rq3_calibration.py",
        )
    ]
    for folder, pattern in (
        ("components", "*.py"),
        ("views", "*.py"),
        ("assets", "*.css"),
        ("assets", "*.svg"),
    ):
        files.extend((ROOT / "app" / folder).glob(pattern))
    files.extend(AGG_DIR / f"{name}.parquet" for name in TABLES)
    lines = (ROOT / "requirements.txt").read_text(encoding="utf-8").splitlines()
    deps = [line for line in lines if line.partition("==")[0] in PACKAGES]
    if {line.partition("==")[0] for line in deps} != PACKAGES:
        raise ValueError("Missing runtime dependency")
    for path in files:
        if not path.is_file() or not path.resolve().is_relative_to(ROOT):
            raise FileNotFoundError(path)
    output.parent.mkdir(parents=True, exist_ok=True)
    tmp = output.with_suffix(".zip.tmp")
    with ZipFile(tmp, "w", ZIP_DEFLATED) as archive:
        for path in sorted(files):
            archive.write(path, path.relative_to(ROOT).as_posix())
        archive.write(ROOT / "docs/web_deploy.md", "README.md")
        archive.writestr("requirements.txt", "\n".join(deps) + "\n")
        archive.writestr("packages.txt", "libgomp1\n")
    tmp.replace(output)


if __name__ == "__main__":
    target = REPORTS_DIR / "web" / "STATS19_Streamlit.zip"
    build(target)
    print(target, target.stat().st_size)
