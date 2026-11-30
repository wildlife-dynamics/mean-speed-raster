"""Record subject-group observations from the Sample EarthRanger for mock-IO test runs.

With ``mock_io: true``, ``dev/pytest-cli.sh`` serves the parquet written here in place of
``get_subjectgroup_observations``, so CI never calls EarthRanger. The data is a real
response from the local Sample EarthRanger (fake data, Africa scenario), fetched with
the same arguments the workflow's "Subject Group" step uses, so nothing sensitive is
committed and it matches what a live run sees.

The defaults below match the ``sample-er-mock`` case in ``test-cases.yaml``. If you
change the group or the dates, update that case's ``time_range`` to match.

Start the Sample EarthRanger first (``curl -s http://127.0.0.1:8797/api/sample`` should
answer), then from the repo root:

    pixi run --manifest-path ecoscope-workflows-mean-speed-raster-workflow/pixi.toml \
        python dev/record_mock_observations.py
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
from pathlib import Path

from ecoscope.platform.connections import EarthRangerSourceConnection
from ecoscope.platform.tasks.filter._filter import UTC_TIMEZONEINFO, TimeRange
from ecoscope.platform.tasks.io._earthranger import get_subjectgroup_observations

OUT = Path(__file__).parent / "mock-io" / "get-subjectgroup-observations.example-return.parquet"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--server", default="http://127.0.0.1:8797")
    parser.add_argument("--group", default="Kruger Collars")
    parser.add_argument("--since", default="2025-06-01T00:00:00")
    parser.add_argument("--until", default="2025-06-30T23:59:59")
    args = parser.parse_args()

    client = EarthRangerSourceConnection(
        server=args.server, username="demo", password="demo"
    ).get_client()
    time_range = TimeRange(
        since=datetime.fromisoformat(args.since).replace(tzinfo=timezone.utc),
        until=datetime.fromisoformat(args.until).replace(tzinfo=timezone.utc),
        timezone=UTC_TIMEZONEINFO,
    )
    # Same arguments as the spec's subjectgroup_observations step.
    gdf = get_subjectgroup_observations(
        client=client,
        subject_group_name=args.group,
        time_range=time_range,
        raise_on_empty=True,
        include_details=True,
        include_subjectsource_details=False,
        filter="clean",
        include_subject_additional=False,
    )

    OUT.parent.mkdir(parents=True, exist_ok=True)
    gdf.to_parquet(OUT)
    counts = gdf.groupby("extra__subject__name").size().to_dict()
    print(f"Wrote {len(gdf)} fixes for {counts} to {OUT} ({OUT.stat().st_size / 1e6:.1f} MB)")


if __name__ == "__main__":
    main()
