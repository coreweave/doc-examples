# /// script
# dependencies = [
#     "marimo>=0.26.1",
#     "numpy==2.5.5",
#     "pytorch-ignite",
#     "torch==2.16.0",
#     "torchvision==0.29.2",
#     "tqdm==4.70.2",
#     "wandb",
# ]
# ///

import marimo

__generated_with = "0.25.2"
app = marimo.App(width="full", auto_download=["html"])


@app.cell
def _():
    import marimo as mo
    import torch
    import wandb

    from argparse import ArgumentParser
    from torch import nn
    from torch.optim import SGD
    from torch.utils.data import DataLoader
    import torch.nn.functional as F
    from torchvision.transforms import Compose, ToTensor, Normalize
    from torchvision.datasets import MNIST
    from ignite.engine import Events, create_supervised_trainer, create_supervised_evaluator
    from ignite.handlers.wandb_logger import WandBLogger, OutputHandler
    from ignite.metrics import Accuracy, Loss
    from tqdm import tqdm

    return (
        Accuracy,
        Compose,
        DataLoader,
        Events,
        F,
        Loss,
        MNIST,
        Normalize,
        SGD,
        ToTensor,
        WandBLogger,
        create_supervised_evaluator,
        create_supervised_trainer,
        mo,
        nn,
        torch,
        tqdm,
        wandb,
    )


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
    - A name for your [project](https://docs.coreweave.com/products/wandb/track/project-page#projects). The default project is set to `pytorch_ignite`.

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
                value="pytorch_ignite",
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
    entity = _submission["entity"]
    project = _submission["project"].strip()

    mo.callout(f"Using {entity} entity and {project} project.", kind="success")
    return entity, project


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Define model
    """)
    return


@app.cell
def _(
    Accuracy,
    Compose,
    DataLoader,
    Events,
    F,
    Loss,
    MNIST,
    Normalize,
    SGD,
    ToTensor,
    WandBLogger,
    create_supervised_evaluator,
    create_supervised_trainer,
    entity,
    nn,
    project,
    torch,
    tqdm,
):
    class Net(nn.Module):
        def __init__(self):
            super(Net, self).__init__()
            self.conv1 = nn.Conv2d(1, 10, kernel_size=5)
            self.conv2 = nn.Conv2d(10, 20, kernel_size=5)
            self.conv2_drop = nn.Dropout2d()
            self.fc1 = nn.Linear(320, 50)
            self.fc2 = nn.Linear(50, 10)

        def forward(self, x):
            x = F.relu(F.max_pool2d(self.conv1(x), 2))
            x = F.relu(F.max_pool2d(self.conv2_drop(self.conv2(x)), 2))
            x = x.view(-1, 320)
            x = F.relu(self.fc1(x))
            x = F.dropout(x, training=self.training)
            x = self.fc2(x)
            return F.log_softmax(x, dim=-1)


    def get_data_loaders(train_batch_size, val_batch_size):
        data_transform = Compose([ToTensor(), Normalize((0.1307,), (0.3081,))])

        train_loader = DataLoader(MNIST(download=True, root=".", transform=data_transform, train=True),
                                  batch_size=train_batch_size, shuffle=True)

        val_loader = DataLoader(MNIST(download=False, root=".", transform=data_transform, train=False),
                                batch_size=val_batch_size, shuffle=False)
        return train_loader, val_loader


    def run(train_batch_size, val_batch_size, epochs, lr, momentum, log_interval):
        train_loader, val_loader = get_data_loaders(train_batch_size, val_batch_size)
        model = Net()

        if torch.cuda.is_available():
            device = 'cuda'
        else:
            device = 'cpu'

        model = model.to(device)
        optimizer = SGD(model.parameters(), lr=lr, momentum=momentum)
        trainer = create_supervised_trainer(model, optimizer, F.nll_loss, device=device)
        evaluator = create_supervised_evaluator(model,
                                                metrics={'accuracy': Accuracy(),
                                                         'nll': Loss(F.nll_loss)},
                                                device=device)

        desc = "ITERATION - loss: {:.2f}"
        pbar = tqdm(
            initial=0, leave=False, total=len(train_loader),
            desc=desc.format(0)
        )

        @trainer.on(Events.ITERATION_COMPLETED(every=log_interval))
        def log_training_loss(engine):
            pbar.desc = desc.format(engine.state.output)
            pbar.update(log_interval)
            #wandb.log({"train loss": engine.state.output})

        @trainer.on(Events.EPOCH_COMPLETED)
        def log_training_results(engine):
            pbar.refresh()
            evaluator.run(train_loader)
            metrics = evaluator.state.metrics
            avg_accuracy = metrics['accuracy']
            avg_nll = metrics['nll']
            tqdm.write(
                "Training Results - Epoch: {}  Avg accuracy: {:.2f} Avg loss: {:.2f}"
                .format(engine.state.epoch, avg_accuracy, avg_nll)
            )

        @trainer.on(Events.EPOCH_COMPLETED)
        def log_validation_results(engine):
            evaluator.run(val_loader)
            metrics = evaluator.state.metrics
            avg_accuracy = metrics['accuracy']
            avg_nll = metrics['nll']
            tqdm.write(
                "Validation Results - Epoch: {}  Avg accuracy: {:.2f} Avg loss: {:.2f}"
                .format(engine.state.epoch, avg_accuracy, avg_nll))

            pbar.n = pbar.last_print_n = 0
            #wandb.log({"validation loss": avg_nll})
            #wandb.log({"validation accuracy": avg_accuracy})

        wandb_logger = WandBLogger(
            entity=entity,
            project=project,
            name="cnn-mnist",
            config={"max_epochs": epochs,"batch_size":train_batch_size},
            tags=["pytorch-ignite", "minst"]
        )
        '''
        Attach the Object to the output handlers:
        1) Log training loss - attach to trainer
        2) Log validation loss - attach to evaluator
        3) Log optional Parameters
        4) Watch the model
        '''
        wandb_logger.attach_output_handler(
            trainer,
            event_name=Events.ITERATION_COMPLETED,
            tag="training",
            output_transform=lambda loss: {"loss": loss}
        )

        wandb_logger.attach_output_handler(
            evaluator,
            event_name=Events.EPOCH_COMPLETED,
            tag="training",
            metric_names=["nll", "accuracy"],
            global_step_transform=lambda *_: trainer.state.iteration
        )

        wandb_logger.attach_opt_params_handler(
            trainer,
            event_name=Events.ITERATION_STARTED,
            optimizer=optimizer,
            param_name='lr'  # optional
        )

        wandb_logger.watch(model)

        trainer.run(train_loader, max_epochs=epochs)
        pbar.close()

    return (run,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Train
    """)
    return


@app.cell
def _(run):
    # Train Model
    batch_size = 256 #128,256,64
    val_batch_size = 100
    epochs = 10
    lr = 0.001
    momentum = 0.1
    log_interval = 10

    run(batch_size, val_batch_size, epochs, lr, momentum,log_interval)
    return


if __name__ == "__main__":
    app.run()
