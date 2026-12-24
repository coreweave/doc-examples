# /// script
# dependencies = [
#     "marimo>=0.26.1",
#     "wandb",
# ]
# ///

import marimo

__generated_with = "0.25.2"
app = marimo.App()


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Weights & Biases Quickstart

    Use Weights & Biases to track, visualize, and manage machine learning experiments of any size.
    """)
    return


@app.cell
def _():
    import marimo as mo
    import wandb
    import random
    import os

    return mo, random, wandb


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Authenticate with Weights & Biases

    Paste your [Forge API key](https://docs.coreweave.com/products/wandb/platform/hosting/iam/api-keys)
    and select **Connect to Weights & Biases**. Enter your key each time you start
    a fresh molab session. The key stays in memory for that session.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    wandb_api_form = mo.ui.text(
        kind="password",
        label="Forge API key",
        full_width=True,
    ).form(
        submit_button_label="Connect to Weights & Biases",
        clear_on_submit=True,
    )
    wandb_api_form
    return (wandb_api_form,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    If the verification cell below is marked stale after you submit the form, run it to verify your key.
    """)
    return


@app.cell(hide_code=True)
def _(mo, wandb, wandb_api_form):
    from wandb.sdk.lib.service.service_connection import (
        WandbApiFailedError as _WandbApiFailedError,
    )

    mo.stop(wandb_api_form.value is None)
    _api_key = wandb_api_form.value.strip()
    mo.stop(not _api_key, mo.callout("Enter your Forge API key.", kind="danger"))

    try:
        _api = wandb.Api(api_key=_api_key, timeout=15)
        _viewer = _api.viewer
        wandb.setup(wandb.Settings(api_key=_api_key, base_url=_api.settings["base_url"]))
    except (wandb.errors.Error, _WandbApiFailedError, ValueError):
        mo.stop(
            True,
            mo.callout(
                "Could not authenticate with Weights & Biases. Check your Forge API key and try again.",
                kind="danger",
            ),
        )

    available_entities = sorted({
        _value
        for _value in (getattr(_viewer, "entity", None), *_viewer.teams)
        if _value
    })
    mo.stop(
        not available_entities,
        mo.callout(
            "Authenticated with Weights & Biases, but no personal or team entities were found.",
            kind="warn",
        ),
    )

    mo.callout("Authenticated with Weights & Biases.", kind="success")
    return (available_entities,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Set your team and project

    Run the following cell and specify your:

    - Weights & Biases team entity.
    - A name for your [project](https://docs.coreweave.com/products/wandb/track/project-page#projects). The default project is `wandb-quickstart`.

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
                value="wandb-quickstart",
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
    ## Create a machine learning training experiment

    The following example simulates a simple training experiment and logs metrics to Weights & Biases.

    Define a `config` dictionary with the input values for the experiment, such as the number of epochs and the learning rate.

    Next, initialize a Weights & Biases run with [`wandb.init()`](https://docs.wandb.ai/models/ref/python/functions/init). The run records the config, metrics, and other information from the training script.

    Inside the training loop, the script simulates an accuracy and loss value for each epoch. It then logs those values to Weights & Biases with `run.log()`. After the script runs, you can view the logged metrics in the Weights & Biases App.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Experiment
    """)
    return


@app.cell
def _(entity, project, random, wandb):
    # Dictionary with hyperparameters
    config = {
        'epochs' : 10,
        'lr' : 0.01
    }

    with wandb.init(entity=entity, project=project, config=config) as run:
        offset = random.random() / 5
        print(f"lr: {config['lr']}")

        # Simulate a training run
        for epoch in range(2, config['epochs']):
            acc = 1 - 2**-config['epochs'] - random.random() / config['epochs'] - offset
            loss = 2**-config['epochs'] + random.random() / config['epochs'] + offset
            print(f"epoch={epoch}, accuracy={acc}, loss={loss}")
            run.log({"accuracy": acc, "loss": loss})
    return


if __name__ == "__main__":
    app.run()
