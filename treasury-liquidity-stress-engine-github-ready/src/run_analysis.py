from build_database import main as build_database_main
from baseline_metrics import main as baseline_metrics_main
from stress_engine import main as stress_engine_main
from strategy_engine import main as strategy_engine_main
from visualizations import main as visualizations_main


def print_pipeline_step(step_number: int, title: str) -> None:
    """
    Print a clear heading for each pipeline stage.
    """
    print("\n" + "#" * 100)
    print(f"STEP {step_number}: {title}")
    print("#" * 100)


def main() -> None:
    """
    Run the full project pipeline from database build to final charts.
    """
    print_pipeline_step(1, "Build and seed the SQLite database")
    build_database_main()

    print_pipeline_step(2, "Run baseline liquidity analytics")
    baseline_metrics_main()

    print_pipeline_step(3, "Run stress scenario engine")
    stress_engine_main()

    print_pipeline_step(4, "Run treasury strategy decision engine")
    strategy_engine_main()

    print_pipeline_step(5, "Generate visual outputs")
    visualizations_main()

    print("\nFull treasury liquidity analysis pipeline completed successfully.")


if __name__ == "__main__":
    main()
