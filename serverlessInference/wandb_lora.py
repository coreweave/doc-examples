# SPDX-FileCopyrightText: 2026 CoreWeave, Inc.
# SPDX-License-Identifier: MIT

# /// script
# requires-python = ">=3.13"
# dependencies = [
#     "marimo",
#     "accelerate",
#     "openai",
#     "peft",
#     "torch",
#     "transformers",
#     "wandb",
# ]
# ///

import marimo

__generated_with = "0.25.2"
app = marimo.App()


@app.cell
def _():
    import marimo as mo
    import wandb

    return mo, wandb


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    # LoRA Inference with Weights & Biases

    This demo shows how to create a Low-Rank Adaptation (LoRA), upload it to Weights & Biases as a model [artifact](https://docs.coreweave.com/products/wandb/artifacts), and run inference against it.

    This notebook creates an identity LoRA, which doesn't train anything, so you don't need a GPU. After you upload the LoRA, you can use it for chat completion requests from any environment. See [Weights & Biases Inference](https://docs.wandb.ai/inference) to learn more.

    For the base models that support LoRA inference, see [Supported base models](https://docs.coreweave.com/products/inference/serverless/lora#supported-base-models).
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Authenticate with Weights & Biases

    Paste your [Forge API key](https://docs.coreweave.com/products/wandb/platform/hosting/iam/api-keys) into the password field below. Keep your key out of the notebook’s source code.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    def _validate_api_key(value):
        if value is None:
            return None
        if not value["api_key"].strip():
            return "Enter your Forge API key."
        return None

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
            validate=_validate_api_key,
            bordered=True,
            on_change=_notify_submission,
        )
    )

    wandb_api_form
    return (wandb_api_form,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    After submitting the API key, run the following cell to verify the credentials and load your available Weights & Biases entities.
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
            key=_api_key,
            relogin=True,
            verify=True,
            prompt=False,
        )
    except (wandb.errors.Error, ValueError):
        _login_ok = False

    mo.stop(
        not _login_ok,
        mo.callout("Check your API key, then connect again.", kind="danger"),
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

    # The default entity comes first, followed by the account's teams.
    default_entity = getattr(_viewer, "entity", None) or None
    available_entities = ([default_entity] if default_entity else []) + sorted(
        {_team for _team in _viewer.teams if _team and _team != default_entity}
    )
    mo.stop(
        not available_entities,
        mo.callout(
            "Weights & Biases authenticated successfully, but no default entity or teams were found.",
            kind="danger",
        ),
    )

    api_key = _api_key

    mo.callout(
        mo.md(
            "✓ Credentials verified. "
            + (
                "Confirm your default entity or choose a team below."
                if default_entity
                else "You have no default entity. Choose a team below."
            )
        ),
        kind="success",
    )
    return api_key, available_entities, default_entity


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Set your team and project

    Run the following cell and specify your:

    - Weights & Biases entity: your default entity or one of your teams.
    - A name for your [project](https://docs.coreweave.com/products/wandb/track/project-page#projects). The default project is `lora-inference`.

    Then click **Select**.

    > If the project doesn't exist, Weights & Biases creates it when the first run starts, provided you have write access.
    """)
    return


@app.cell(hide_code=True)
def _(available_entities, default_entity, mo):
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
        mo.md("{entity}\n\n{project}\n\n")
        .batch(
            entity=mo.ui.dropdown(
                options=available_entities,
                value=default_entity,
                label="Weights & Biases entity",
                searchable=True,
                full_width=True,
            ),
            project=mo.ui.text(
                value="lora-inference",
                label="Project",
                full_width=True,
            ),       
        )
        .form(
            submit_button_label="Select",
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

    mo.callout(
        mo.md(f"✓ Selected `{entity}/{project}`."),
        kind="success",
    )
    return entity, project


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## LoRA details

    Set the base model and LoRA configuration. This notebook uses `meta-llama/Llama-3.1-8B-Instruct`, one of the [supported base models](https://docs.coreweave.com/products/inference/serverless/lora#supported-base-models).

    ### Get access to the base model

    `meta-llama/Llama-3.1-8B-Instruct` is a gated model. You must request access from Meta on Hugging Face before this notebook can download it.

    1. Sign in to [Hugging Face](https://huggingface.co) and open the [model page](https://huggingface.co/meta-llama/Llama-3.1-8B-Instruct).
    2. Accept the Llama 3.1 Community License. Approval can take a short time.
    3. Create a [Hugging Face access token](https://huggingface.co/settings/tokens) with read access.
    4. Paste the token into the field below.

    Without access, the model download fails.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    hf_token_form = (
        mo.md("{hf_token}")
        .batch(
            hf_token=mo.ui.text(
                kind="password",
                label="Hugging Face access token",
                full_width=True,
            )
        )
        .form(
            submit_button_label="Set token",
            bordered=True,
        )
    )

    hf_token_form
    return (hf_token_form,)


@app.cell(hide_code=True)
def _(hf_token_form, mo):
    import os as _os

    mo.stop(hf_token_form.value is None)

    _token = hf_token_form.value["hf_token"].strip()
    mo.stop(
        not _token,
        mo.callout("Enter a Hugging Face access token.", kind="danger"),
    )

    _os.environ["HF_TOKEN"] = _token
    hf_token_ready = True

    mo.callout(mo.md("✓ Hugging Face token set."), kind="success")
    return (hf_token_ready,)


@app.cell
def _():
    # LoRA Details
    BASE_MODEL = "meta-llama/Llama-3.1-8B-Instruct"
    LORA_RANK = 8
    LORA_ALPHA = 32

    # Artifact and run names
    ARTIFACT_NAME = "lora-llama"
    RUN_NAME = "model-001"
    return ARTIFACT_NAME, BASE_MODEL, LORA_ALPHA, LORA_RANK, RUN_NAME


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Provision LoRA

    In a production workflow, you would train/update your LoRA here as needed. For this inference demo, we're just creating an identity LoRA that has no effect on the base model's generations.
    """)
    return


@app.cell
def _(BASE_MODEL, LORA_ALPHA, LORA_RANK, hf_token_ready, mo):
    mo.stop(not hf_token_ready)

    import tempfile

    from openai import AsyncOpenAI
    from peft import LoraConfig, get_peft_model
    from peft.tuners.lora import LoraLayer
    from transformers import AutoConfig, AutoModelForCausalLM, AutoTokenizer
    from accelerate import init_empty_weights

    # Create temp directory
    # Keep the TemporaryDirectory object alive until the upload finishes.
    # Python also removes the folder if the notebook exits first.
    lora_tmp = tempfile.TemporaryDirectory(prefix="identity_lora_")
    lora_dir = lora_tmp.name

    # Build the model structure without downloading or allocating the base
    # weights. Only the LoRA matrices are created, so no GPU is needed.
    print(f"Loading model config: {BASE_MODEL}")
    with init_empty_weights():
        base_model = AutoModelForCausalLM.from_config(
            AutoConfig.from_pretrained(BASE_MODEL)
        )

    peft_model = get_peft_model(
        base_model,
        LoraConfig(
            r=LORA_RANK,
            lora_alpha=LORA_ALPHA,
            target_modules=["q_proj", "k_proj", "v_proj", "o_proj",
                            "gate_proj", "up_proj", "down_proj"],
            lora_dropout=0,
            bias="none",
            task_type="CAUSAL_LM",
        ),
    )

    # Materialize the LoRA matrices. Initialization sets B to zeros, so the
    # adapter is an identity: it has no effect on the base model's output.
    for _module in peft_model.modules():
        if isinstance(_module, LoraLayer):
            _module.lora_A["default"].to_empty(device="cpu")
            _module.lora_B["default"].to_empty(device="cpu")
            _module.reset_lora_parameters("default", True)

    # Save LoRA to disk before uploading for inference
    print(f"Saving to {lora_dir}")
    peft_model.save_pretrained(lora_dir)
    AutoTokenizer.from_pretrained(BASE_MODEL).save_pretrained(lora_dir)
    return AsyncOpenAI, lora_dir, lora_tmp


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Upload Artifact

    Once your LoRA has been prepared, you can upload it to Weights & Biases as an artifact. Make sure to set the storage region to be `coreweave-us` to enable LoRA inference.

    After the upload finishes, the notebook deletes the local adapter files. To upload again, rerun the **Provision LoRA** cell to rebuild the adapter.
    """)
    return


@app.cell
def _(ARTIFACT_NAME, BASE_MODEL, RUN_NAME, entity, lora_dir, lora_tmp, mo, project, wandb):
    from pathlib import Path as _Path

    # The adapter files are deleted after each upload. If this cell reruns
    # on its own, stop with instructions instead of a confusing path error.
    mo.stop(
        not _Path(lora_dir).is_dir(),
        mo.callout(
            mo.md(
                "The local adapter files were already deleted after the last upload. "
                "Rerun the **Provision LoRA** cell to rebuild the adapter."
            ),
            kind="warn",
        ),
    )

    try:
        with wandb.init(entity=entity, project=project, name=RUN_NAME) as run:

            artifact = wandb.Artifact(
                name=ARTIFACT_NAME,
                type="lora",
                metadata={"wandb.base_model": BASE_MODEL},
                storage_region="coreweave-us",
            )
            artifact.add_dir(lora_dir)
            run.log_artifact(artifact)
            artifact.wait()
    finally:
        # Remove the local adapter files, whether or not the upload succeeded.
        lora_tmp.cleanup()
    return (artifact,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## LoRA Inference Requests

    Once your LoRA has been uploaded as an artifact, it is ready to be used in inference requests. The artifact's path consists of the entity, project, artifact name, and artifact version:

    `wandb-artifact:///<entity>/<project>/<artifact>:<version>`

    Weights & Biases assigns the artifact version automatically. It increases by one each time you upload a new version of the same artifact, so `v0` is the first upload, `v1` is the second, and so on. The version number is not a training step. After the upload finishes, the notebook reads the version from the uploaded artifact. For example, the second upload of the `lora-llama` artifact in the `lora-inference` project of the `my-team` entity has this model name:

    `wandb-artifact:///my-team/lora-inference/lora-llama:v1`
    """)
    return


@app.cell
async def _(AsyncOpenAI, api_key, artifact, entity, project):
    model_name = f"wandb-artifact:///{entity}/{project}/{artifact.name}"
    print(f"Model name: {model_name}")

    client = AsyncOpenAI(
        api_key=api_key,
        base_url="https://api.inference.wandb.ai/v1"
    )

    response = await client.chat.completions.create(
        model=model_name,
        messages=[
            {"role": "user", "content": "Say 'Hello World!' and nothing else."}
        ],
        max_tokens=10
    )
    print(f"Response: {response.choices[0].message.content}")
    return


if __name__ == "__main__":
    app.run()
