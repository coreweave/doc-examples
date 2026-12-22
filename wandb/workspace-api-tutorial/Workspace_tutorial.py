# /// script
# dependencies = [
#     "marimo>=0.26.1",
#     "wandb",
#     "wandb-workspaces",
# ]
# ///

import marimo

__generated_with = "0.25.2"
app = marimo.App(width="full")


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    <img src="http://wandb.me/logo-im-png" width="400" alt="Weights & Biases" />
    <!--- @wandbcode{intro-colab} -->

    # Tutorial for [Programmatic Workspace](https://docs.wandb.ai/guides/app/pages/workspaces#saved-workspace-views)

    ### Overview
    * [wandb-workspaces](https://github.com/wandb/wandb-workspaces/tree/main) is a Python library for programmatically working with Weights & Biases workspaces and Reports.

    * Programmatically create and customize workspaces by defining configurations, setting panel layouts, and organizing sections. Load and modify workspaces via URL, filter and group runs using expressions, and customize run appearances.

    ### Known limitations
    * Only compatible with [Saved Views](https://docs.wandb.ai/guides/app/pages/workspaces#workspace-types) (URLs ending with ?nw=...). Clone a `Personal Workspace` as a `Saved View` for programmatic interaction.

    ### Notebook Instructions
    * This notebook will create the project, log sample a to it, and then demonstrate the workspace examples using this data.
    * Run each cell step by step. The notebook will log sample data to a project named `workspace-api-example`.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    # 1. Install and Import Dependencies
    """)
    return


@app.cell
def _():
    import marimo as mo

    return (mo,)


@app.cell
def _():
    # Import dependencies

    import os
    import wandb
    import wandb_workspaces.workspaces as ws
    import wandb_workspaces.reports.v2 as wr # We use the Reports API for adding panels

    # Improve output formatting
    # magic command not supported in marimo; please file an issue to add support
    # %load_ext rich
    return wandb, wr, ws


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Authenticate with Weights & Biases

    Paste your [Forge API key](https://docs.coreweave.com/products/wandb/platform/hosting/iam/api-keys) into the password field below. Keep your key out of the notebook’s source code.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    def _notify_submission(_value):
        mo.status.toast(
            "Credentials submitted",
            "Run the next cell to verify them with Weights & Biases.",
        )

    wandb_api_form = (
        mo.md("{api_key}")
        .batch(
            api_key=mo.ui.text(
                kind="password",
                label="Forge API key",
                full_width=True,
            )
        )
        .form(
            submit_button_label="Connect to Weights & Biases",
            bordered=True,
            on_change=_notify_submission,
        )
    )

    wandb_api_form
    return (wandb_api_form,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    After submitting the API key, run the following cell to verify the
    credentials and load your available Weights & Biases entities.
    """)
    return


@app.cell(hide_code=True)
def _(mo, wandb, wandb_api_form):
    from wandb.sdk.lib.service.service_connection import (
        WandbApiFailedError as _WandbApiFailedError,
    )

    mo.stop(wandb_api_form.value is None)

    _submission = wandb_api_form.value
    _api_key = _submission["api_key"].strip()

    try:
        _login_ok = wandb.login(
            key=_api_key or None,
            relogin=bool(_api_key),
            verify=True,
            prompt=False,
        )
    except (wandb.errors.Error, ValueError):
        _login_ok = False

    mo.stop(
        not _login_ok,
        mo.callout("Check your API key or saved credentials, then connect again.", kind="danger"),
    )

    try:
        _api = wandb.Api(timeout=15)
        _viewer = _api.viewer
    except (wandb.errors.Error, _WandbApiFailedError, ValueError):
        mo.stop(
            True,
            mo.callout(
                "Weights & Biases verified the credentials but could not retrieve your account entities.",
                kind="danger",
            ),
        )

    available_entities = sorted({
        _value
        for _value in (
            getattr(_viewer, "entity", None),
            *_viewer.teams,
        )
        if _value
    })
    mo.stop(
        not available_entities,
        mo.callout(
            "Weights & Biases authenticated successfully, but no personal or team entities were found.",
            kind="danger",
        ),
    )

    mo.callout(
        mo.md("✓ Credentials verified. Specify your team entity below."),
        kind="success",
    )
    return (available_entities,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Set your team and project

    Run the following cell and specify your:

    - Weights & Biases team entity.
    - A name for your [project](https://docs.coreweave.com/products/wandb/track/project-page#projects). The default project is set to `custom_tf_training_loops`.

    Then select **Use this Weights & Biases target**.

    > If the project doesn't exist, Weights & Biases creates it when the first run starts, provided you have write access.
    """)
    return


@app.cell(hide_code=True)
def _(available_entities, mo):
    def _validate_wandb_target(value):
        if value is None:
            return None
        if not value["entity"]:
            return "Select a Weights & Biases entity."
        if not value["project"].strip():
            return "Enter a project name."
        return None

    def _notify_wandb_submission(_value):
        mo.status.toast(
            "Weights & Biases target selected",
            "Run the next cell to confirm the destination.",
        )

    wandb_setup_form = (
        mo.md("{entity}\n\n{project}")
        .batch(
            entity=mo.ui.dropdown(
                options=available_entities,
                value=available_entities[0],
                label="Weights & Biases entity",
                searchable=True,
                full_width=True,
            ),
            project=mo.ui.text(
                value="workspace-api-example",
                label="Project",
                full_width=True,
            ),
        )
        .form(
            submit_button_label="Use this Weights & Biases target",
            validate=_validate_wandb_target,
            on_change=_notify_wandb_submission,
            bordered=True,
        )
    )

    wandb_setup_form
    return (wandb_setup_form,)


@app.cell(hide_code=True)
def _(mo, wandb_setup_form):
    mo.stop(wandb_setup_form.value is None)

    _submission = wandb_setup_form.value
    _entity = _submission["entity"]
    _project = _submission["project"].strip()

    entity = _entity
    project = _project
    return entity, project


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    # 2. Create a Project to interact with programmatically for notebook examples

    Create a new project or load an existing workspace with its unique `Saved view` URL. For this notebook, we will create a new workspace to use.
    """)
    return


@app.cell
def _():
    # Alternatively, you can load an existing view from a W&B via URL with ws.Workspace.from_url

    # wandb.login()

    # workspace = ws.Workspace.from_url("https://wandb.ai/[SOURCE-ENTITY]/[SOURCE-USER]?nw=abc").

    #  workspace = ws.Workspace(
    #  entity="NEW-ENTITY",
    #  project=NEW-PROJECT,
    #  name="NEW-SAVED-VIEW-NAME",)
    return


@app.cell
def _(entity, project, wandb):
    # Function to create a new project and log sample data
    def create_project_and_log_data():

        # Initialize a run to log some sample data
        with wandb.init(entity=entity, project=project, name="sample_run") as run:
            for step in range(100):
                run.log({
                    "Step": step,
                    "val_loss": 1.0 / (step + 1),
                    "val_accuracy": step / 100.0,
                    "train_loss": 1.0 / (step + 2),
                    "train_accuracy": step / 110.0,
                    "f1_score": step / 100.0,
                    "recall": step / 120.0,
                })
        return project

    # Create a new project and log data
    create_project_and_log_data()
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    # 3. Programmatic Workspace Examples
    The API allows you to create, manage, and customize workspaces programmatically. These capabilities are designed to help you organize and visualize your machine learning experiments more effectively.

    Below are examples for using programmatic workspace features:
    """)
    return


@app.cell
def _(ws):
    # See all available settings for workspaces, sections, and panels.
    all_settings_objects = [x for x in dir(ws) if isinstance(getattr(ws, x), type)]
    all_settings_objects
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Creating a workspace `saved view`

    This example demonstrates how to create a new workspace and populate it with sections and panels. Workspaces can be edited like regular Python objects, providing flexibility and ease of use.
    """)
    return


@app.cell
def _(entity, project, wr, ws):
    def sample_workspace_saved_example(entity: str, project: str) -> str:
        workspace: ws.Workspace = ws.Workspace(
            name="Example W&B Workspace",
            entity=entity,
            project=project,
            sections=[
                ws.Section(
                    name="Validation Metrics",
                    panels=[
                        wr.LinePlot(x="Step", y=["val_loss"]),
                        wr.BarPlot(metrics=["val_accuracy"]),
                        wr.ScalarChart(metric="f1_score", groupby_aggfunc="mean"),
                    ],
                    is_open=True,
                ),
            ],
        )
        workspace.save()
        print("Sample Workspace saved.")
        return workspace.url

    workspace_url: str = sample_workspace_saved_example(entity, project)
    return (workspace_url,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Loading a workspace from a URL

    This example demonstrates how to load an existing workspace and save it as a new view. This allows you to easily duplicate and customize workspaces without affecting the original setup.
    """)
    return


@app.cell
def _(workspace_url: str, ws):
    def save_new_workspace_view_example(url: str) -> None:
        workspace: ws.Workspace = ws.Workspace.from_url(url)

        workspace.name = "Updated Workspace Name"
        workspace.save()

        print(f"Workspace saved as new view.")

    save_new_workspace_view_example(workspace_url)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Basic Settings

    This example demonstrates how to create a workspace, add sections with panels, and configure settings for the workspace, individual sections, and panels.
    """)
    return


@app.cell
def _(entity, project, wr, ws):
    # Function to create and configure a workspace with custom settings
    def custom_settings_example(entity: str, project: str) -> None:
        workspace: ws.Workspace = ws.Workspace(name="An example workspace", entity=entity, project=project)
        workspace.sections = [
            ws.Section(
                name="Validation",
                panels=[
                    wr.LinePlot(x="Step", y=["val_loss"]),
                    wr.LinePlot(x="Step", y=["val_accuracy"]),
                    wr.ScalarChart(metric="f1_score", groupby_aggfunc="mean"),
                    wr.ScalarChart(metric="recall", groupby_aggfunc="mean"),
                ],
                is_open=True,
            ),
            ws.Section(
                name="Training",
                panels=[
                    wr.LinePlot(x="Step", y=["train_loss"]),
                    wr.LinePlot(x="Step", y=["train_accuracy"]),
                ],
                is_open=False,
            ),
        ]

        workspace.settings = ws.WorkspaceSettings(
            x_axis="Step",
            x_min=0,
            x_max=75,
            smoothing_type="gaussian",
            smoothing_weight=20.0,
            ignore_outliers=False,
            remove_legends_from_panels=False,
            tooltip_number_of_runs="default",
            tooltip_color_run_names=True,
            max_runs=20,
            point_visualization_method="bucketing",
            auto_expand_panel_search_results=False,
        )

        section = workspace.sections[0]
        section.panel_settings = ws.SectionPanelSettings(
            x_min=25,
            x_max=50,
            smoothing_type="none",
        )

        panel = section.panels[0]
        panel.title = "Validation Loss Custom Title"
        panel.title_x = "Custom x-axis title"

        workspace.save()
        print("Workspace with custom settings saved.")

    # Run the function to create and configure the workspace
    custom_settings_example(entity, project)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Filtering Runs

    This example demonstrates how to use run filters to templatize powerful filtering capabilities aligned with specific data patterns.
    """)
    return


@app.cell
def _(entity, project, wandb, wr, ws):
    def advanced_filter_example(entity: str, project: str) -> None:
        # Get all runs in the project
        runs: list = wandb.Api().runs(f"{entity}/{project}")

        # Apply multiple filters: val_loss < 0.1, val_accuracy > 0.8, and run name matches regex pattern
        workspace: ws.Workspace = ws.Workspace(
            name="Advanced Filtered Workspace with Regex",
            entity=entity,
            project=project,
            sections=[
                ws.Section(
                    name="Advanced Filtered Section",
                    panels=[
                        wr.LinePlot(x="Step", y=["val_loss"]),
                        wr.LinePlot(x="Step", y=["val_accuracy"]),
                    ],
                    is_open=True,
                ),
            ],
            runset_settings=ws.RunsetSettings(
                filters=[
                    (ws.Summary("val_loss") <= 0.1),  # Filter runs by the 'val_loss' summary
                    (ws.Summary("val_accuracy") >= 0.8),  # Filter runs by the 'val_accuracy' summary
                    (ws.Metric("ID").isin([run.id for run in wandb.Api().runs(f"{entity}/{project}")])),
                ],
                regex_query=True,
            )
        )

        # Add regex search to match run names starting with 's'
        workspace.runset_settings.query = "^s"
        workspace.runset_settings.regex_query = True

        workspace.save()
        print("Workspace with advanced filters and regex search saved.")

    advanced_filter_example(entity, project)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Changing Runs Colors
    This example demonstrates how to change the colors of the runs in a workspace and allows users to programmatically distinguish between different runs by assigning unique colors.
    """)
    return


@app.cell
def _(entity, project, wandb, wr, ws):
    def run_color_example(entity: str, project: str) -> None:
        # Get all runs in the project
        runs: list = wandb.Api().runs(f"{entity}/{project}")

        # Dynamically assign colors to the runs
        run_colors: list = ['purple', 'orange', 'teal', 'magenta']
        run_settings: dict = {}
        for i, run in enumerate(runs):
            run_settings[run.id] = ws.RunSettings(color=run_colors[i % len(run_colors)])

        workspace: ws.Workspace = ws.Workspace(
            name="Run Colors Workspace",
            entity=entity,
            project=project,
            sections=[
                ws.Section(
                    name="Run Colors Section",
                    panels=[
                        wr.LinePlot(x="Step", y=["val_loss"]),
                        wr.LinePlot(x="Step", y=["val_accuracy"]),
                    ],
                    is_open=True,
                ),
            ],
            runset_settings=ws.RunsetSettings(
                run_settings=run_settings
            )
        )

        workspace.save()
        print("Workspace with run colors saved.")

    run_color_example(entity, project)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Grouping Runs

    This example demonstrates how to group runs by specific metrics.
    """)
    return


@app.cell
def _(entity, project, wr, ws):
    def grouping_example(entity: str, project: str) -> None:
        workspace: ws.Workspace = ws.Workspace(
            name="Grouped Runs Workspace",
            entity=entity,
            project=project,
            sections=[
                ws.Section(
                    name="Grouped Runs",
                    panels=[
                        wr.LinePlot(x="Step", y=["val_loss"]),
                        wr.LinePlot(x="Step", y=["val_accuracy"]),
                    ],
                    is_open=True,
                ),
            ],
            runset_settings=ws.RunsetSettings(
                groupby=[ws.Metric("Name")]
            )
        )
        workspace.save()
        print("Workspace with grouped runs saved.")

    grouping_example(entity, project)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Sorting Runs
    This example demonstrates how to sort runs by specific metrics.
    """)
    return


@app.cell
def _(entity, project, wr, ws):
    def sorting_example(entity: str, project: str) -> None:
        workspace: ws.Workspace = ws.Workspace(
            name="Sorted Runs Workspace",
            entity=entity,
            project=project,
            sections=[
                ws.Section(
                    name="Sorted Runs",
                    panels=[
                        wr.LinePlot(x="Step", y=["val_loss"]),
                        wr.LinePlot(x="Step", y=["val_accuracy"]),
                    ],
                    is_open=True,
                ),
            ],
            runset_settings=ws.RunsetSettings(
                order=[ws.Ordering(ws.Summary("val_loss"))] #Order using val_loss summary
            )
        )
        workspace.save()
        print("Workspace with sorted runs saved.")

    sorting_example(entity, project)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    # 4. Putting it all together: comprehenive example

    This example demonstrates how to create a comprehensive workspace, configure its settings, and add panels to sections.
    """)
    return


@app.cell
def _(entity, project, wandb, wr, ws):
    def full_end_to_end_example(entity: str, project: str) -> None:
        # Get all runs in the project
        runs: list = wandb.Api().runs(f"{entity}/{project}")

        # Dynamically assign colors to the runs and create run settings
        run_colors: list = ['red', 'blue', 'green', 'orange', 'purple', 'teal', 'magenta', '#FAC13C']
        run_settings: dict = {}
        for i, run in enumerate(runs):
            run_settings[run.id] = ws.RunSettings(color=run_colors[i % len(run_colors)], disabled=False)

        workspace: ws.Workspace = ws.Workspace(
            name="My Workspace Template",
            entity=entity,
            project=project,
            sections=[
                ws.Section(
                    name="Main Metrics",
                    panels=[
                        wr.LinePlot(x="Step", y=["val_loss"]),
                        wr.LinePlot(x="Step", y=["val_accuracy"]),
                        wr.ScalarChart(metric="f1_score", groupby_aggfunc="mean"),
                    ],
                    is_open=True,
                ),
                ws.Section(
                    name="Additional Metrics",
                    panels=[
                        wr.ScalarChart(metric="precision", groupby_aggfunc="mean"),
                        wr.ScalarChart(metric="recall", groupby_aggfunc="mean"),
                    ],
                ),
            ],
            settings=ws.WorkspaceSettings(
                x_axis="Step",
                x_min=0,
                x_max=100,
                smoothing_type="none",
                smoothing_weight=0,
                ignore_outliers=False,
                remove_legends_from_panels=False,
                tooltip_number_of_runs="default",
                tooltip_color_run_names=True,
                max_runs=20,
                point_visualization_method="bucketing",
                auto_expand_panel_search_results=False,
            ),
            runset_settings=ws.RunsetSettings(
                query="",
                regex_query=False,
                filters=[
                    ws.Summary("val_loss") <= 1,
                    ws.Metric("Name") == "sample_run",
                ],
                groupby=[ws.Metric("Name")],
                order=[ws.Ordering(ws.Summary("Step"), ascending=True)],
                run_settings=run_settings
            )
        )
        workspace.save()
        print("Workspace created and saved.")

    full_end_to_end_example(entity, project)
    return


if __name__ == "__main__":
    app.run()
