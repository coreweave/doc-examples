import marimo

__generated_with = "0.25.2"
app = marimo.App(width="medium")


@app.cell
def _():
    import marimo as mo

    import pandas as pd
    import wandb

    from sklearn.datasets import load_digits

    return load_digits, mo, wandb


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
    After submitting your Forge API key, run the following cell to verify the credentials and load your available Weights & Biases entities.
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
        mo.callout("Check your Forge API key or saved credentials, then connect again.", kind="danger"),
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
    - A name for your [project](https://docs.coreweave.com/products/wandb/track/project-page#projects). The default project is set to `embedding_tutorial`.

    Then select **Use this Weights & Biases target**.

    > If the project doesn't exist, Weights & Biases creates it when the first run starts, provided you have write access.
    """)
    return


@app.cell(hide_code=True)
def _(available_entities, mo):
    from html import escape as _escape

    def _validate_wandb_target(value):
        if value is None:
            return None
        if not value["entity"]:
            return "Select a Weights & Biases entity."
        if not value["project"].strip():
            return "Enter a project name."
        return None

    def _notify_wandb_submission(value):
        if value is None:
            return
        destination = _escape(f"{value['entity']}/{value['project'].strip()}")
        mo.status.toast(
            "Destination selected",
            f"<code>{destination}</code>",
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
                value="embedding_tutorial",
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

    mo.callout(f"Using {entity} entity and {project} project.", kind="success")
    return entity, project


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Hello world example

    Let's view the table as a two dimensional projection. Select the run link returned in the previous cell to view the table you logged.

    Within Weights & Biases UI:

    - Select the gear icon in the table's panel to view the **Query Panel Settings**.
    - From the **Render As** dropdown, select **Combined 2D Projection**
    """)
    return


@app.cell
def _(entity, project, wandb):
    with wandb.init(entity=entity, project=project) as run:
        embeddings = [
            # D1   D2   D3   D4   D5
            [0.2, 0.4, 0.1, 0.7, 0.5], # embedding 1
            [0.3, 0.1, 0.9, 0.2, 0.7], # embedding 2
            [0.4, 0.5, 0.2, 0.2, 0.1], # embedding 3
        ]
        run.log({
            "embeddings": wandb.Table(
                columns = ["D1", "D2", "D3", "D4", "D5"], 
                data    = embeddings
            )
        })
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Digits MNIST example

    The previous example shows the basic mechanics of logging embeddings. Typically you work with many more dimensions and samples.

    This next example uses the MNIST Digits dataset (UCI ML hand-written digits dataset) made available through SciKit-Learn. This dataset contains 1,797 records, each with 64 dimensions. The problem is a 10-class classification use case.
    """)
    return


@app.cell
def _(entity, load_digits, project, wandb):
    with wandb.init(entity=entity, project=project) as run2:

        # Load the dataset
        ds = load_digits(as_frame=True)
        df = ds.data
    
        # Create a "target" column
        df["target"] = ds.target.astype(str)
        cols = df.columns.tolist()
        df = df[cols[-1:] + cols[:-1]]
    
        # Create an "image" column
        df["image"] = df.apply(lambda row: wandb.Image(row[1:].values.reshape(8, 8) / 16.0), axis=1)
        cols = df.columns.tolist()
        df = df[cols[-1:] + cols[:-1]]
    
        run2.log({"digits": df})
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    Select the run link returned in the previous cell.

    Within Weights & Biases UI:

    - Select the gear icon in the table's panel to view the **Query Panel Settings**.
    - From the **Render As** dropdown, select **Combined 2D Projection**
    """)
    return


if __name__ == "__main__":
    app.run()
