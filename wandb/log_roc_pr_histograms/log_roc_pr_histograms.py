# /// script
# requires-python = ">=3.13"
# dependencies = [
#     "datasets==5.2.0",
#     "marimo>=0.26.1",
#     "numpy==2.5.5",
#     "pillow==13.0.0",
#     "scikit-learn==1.10.0",
#     "tensorflow==2.22.0",
#     "wandb==0.31.3",
# ]
# ///

import marimo

__generated_with = "0.25.2"
app = marimo.App(width="medium", auto_download=["html"])


@app.cell
def _():
    import marimo as mo

    import numpy as np
    from datasets import load_dataset
    from PIL import Image
    from sklearn.metrics import precision_recall_curve, roc_curve
    from sklearn.metrics import average_precision_score
    from sklearn.preprocessing import label_binarize

    from tensorflow.keras.applications.inception_v3 import InceptionV3
    from tensorflow.keras.callbacks import Callback
    from tensorflow.keras.layers import Dense, GlobalAveragePooling2D
    from tensorflow.keras.models import Model
    from tensorflow.keras.preprocessing.image import ImageDataGenerator
    import wandb
    from wandb.integration.keras import WandbMetricsLogger

    return (
        Callback,
        Dense,
        GlobalAveragePooling2D,
        ImageDataGenerator,
        InceptionV3,
        Model,
        WandbMetricsLogger,
        label_binarize,
        load_dataset,
        mo,
        np,
        precision_recall_curve,
        wandb,
    )


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    # Log visualizations with Weights & Biases

    Learn how to log visualizations with [Weights & Biases](https://www.wandb.com). In this notebook, you will learn how to log:
    * precision-recall curves (PR curve) per class
    * ROC curve ("receiver operating characteristic", apparently)
    * average precision (across all classes)
    * composite histogram (comparing two distributions of numbers within one model or across different models)

    This notebook explores a transfer learning problem: finetuning InceptionV3 with ImageNet weights to identify 10 types of living things (birds, plants, insects, etc) from 10K photos from [iNaturalist 2017](https://github.com/visipedia/inat_comp).

    In other words, given a photo of a living thing, can the model correctly classify it into one of the 10 classes?

    ![roc_and_pr](https://i.imgur.com/CqGXSzj.png)

    You can see [existing examples in this Weights & Biases project](https://app.wandb.ai/demo-team/custom-charts).

    Note: Hyperparameters like number of epochs and training dataset size are set to minimum values here for demo efficiency. On the full training data, the model should get to the low 80s in validation accuracy within an epoch or so.

    ## Authenticate with Weights & Biases

    Run the following cell. When prompted, specify your [Forge API key](https://docs.coreweave.com/products/wandb/platform/hosting/iam/api-keys):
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
    After submitting your Forge API key, run the following cell to verify the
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
        mo.md(
            "✓ Credentials verified. Choose a personal or team entity below."
        ),
        kind="success",
    )
    return (available_entities,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Set your team and project

    Run the following cell and specify your:

    - Weights & Biases team entity.
    - A name for your [project](https://docs.coreweave.com/products/wandb/track/project-page#projects). The default project is set to `iNaturalist_Classification`.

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
                value="iNaturalist_Classification",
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
    ## Download data

    The next cell downloads 10,000 training images and 2,000 validation images from the [iNaturalist](https://www.inaturalist.org/pages/about) dataset, evenly distributed across 10 classes of living things like birds, insects, plants, and mammals (names given in Latin—so Aves, Insecta, Plantae, etc.

    > Note: This stage might take a few minutes (~3.6GB of data).

    There are different sources to obtain iNaturalist dataset, for this notebooks we'll use Hugging Face's built in `load_dataset()` function to download the image dataset.
    """)
    return


@app.cell
def _(load_dataset, mo):
    # Download dataset from Hugging Face instead.
    _hf_dataset_id = "demoyolo/inaturalist-12k"

    # Set local directory path
    dataset_dir = mo.notebook_dir() / "inaturalist_12K"
    train_dir = dataset_dir / "train"
    val_dir = dataset_dir / "val"

    # Class names (same as the original nature_12K dataset)
    _class_names = [
        "Amphibia", "Animalia", "Arachnida", "Aves", "Fungi",
        "Insecta", "Mammalia", "Mollusca", "Plantae", "Reptilia",
    ]

    # Check if dataset is already locally available to prevent unnecessary waiting, downloading.
    if not (train_dir.exists() and val_dir.exists()):
        with mo.status.spinner("Downloading nature_12K dataset from Hugging Face (~3.8 GB)…"):
            _ds = load_dataset(_hf_dataset_id)

        for _split_name, _split_dir in [("train", _train_dir), ("validation", _val_dir)]:
            _split = _ds[_split_name]
            with mo.status.progress_bar(total=len(_split)) as _bar:
                for _i, _example in enumerate(_split):
                    _label = _class_names[_example["label"]]
                    _class_dir = _split_dir / _label
                    _class_dir.mkdir(parents=True, exist_ok=True)
                    _example["image"].save(_class_dir / f"{_i:05d}.jpg")
                    _bar.update()

    print(f"Dataset saved to:", {dataset_dir})
    return train_dir, val_dir


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    The previous cell prints where the images were saved. You'll note that the images were sorted and saved by their prediction label. For example, the `Amphibia` directory contains salmander, frogs, and other amphibian images.

    ## Transer learning (training)

    Now that we have our dataset locally downloaded, let's define:
    - Data loader that'll load our dataset during training
    - ML experiment configuration
    - Define our training model. To do this, we will:
       - Load InceptionV3 architecture and use ImageNet weights
       - Freeze the base model weights and add two new layers. The new layers we add are the ones that'll get updated during training.
    - Use Weights & Biases to plot PR, ROC, and histograms

    The next cell accomplishes this, it's a little long so let's break it down:
    - The first few lines define the experiment configuration such as the number of batches, epochs, number of images to use for validation and so forth.
    - `build_model()` defines the model we will train. It first loads `InceptionV3`, freezes the base layers, then adds a 2D CNN layer (`GlobalAveragePooling2D`) and a fully connected (linear) layer (`Dense`).
    - `PRMetrics` is a custom Class that we'll use to define our callback and functions we'll call to plot our plots.

    In the next cell we'll run the training experiment.
    """)
    return


@app.cell
def _(
    Callback,
    Dense,
    GlobalAveragePooling2D,
    ImageDataGenerator,
    InceptionV3,
    Model,
    WandbMetricsLogger,
    entity,
    label_binarize,
    np,
    precision_recall_curve,
    project,
    train_dir,
    val_dir,
    wandb,
):
    # experiment configuration saved to W&B
    config_defaults = {
      # number of images used to train--set low for demo training speed
      # you can set this up to 10000 for the full dataset
      "num_train" : 1000, #10000,
      # number of images used to validate--set low for demo training speed
      # you can set this up to 2000 for the full dataset
      "num_val" : 500, #2000,
      "num_classes" : 10,
      "fc_size" : 1024,

      # inceptionV3 settings
      "img_width" : 299,
      "img_height": 299,
      "batch_size" : 32,

      # number of epochs--set low for demo training speed
      # you can set this up to 5, 10, or more for better results 
      "pretrain_epochs" : 1, #5,
      # number of validation data batches to use when computing metrics
      # at the end of each epoch
      "num_log_batches": 15
    }

    def build_model(fc_size, num_classes):
      """Load InceptionV3 with ImageNet weights, freeze it,
      and attach a finetuning top for this classification task"""
      # load InceptionV3 as base
      base = InceptionV3(weights="imagenet", include_top=False)
      # freeze base layers
      for layer in base.layers:
        layer.trainable = False
      x = base.get_layer('mixed10').output 

      # attach a fine-tuning layer
      x = GlobalAveragePooling2D()(x)
      x = Dense(fc_size, activation='relu')(x)
      guesses = Dense(num_classes, activation='softmax')(x)

      model = Model(inputs=base.input, outputs=guesses)
      model.compile(optimizer='rmsprop', loss='categorical_crossentropy', metrics=['accuracy'])
      return model

    def pretrain():
      """Main training loop. This is called pretrain because it freezes the InceptionV3 layers of the model and only trains the new top
      layers on the new data. Subsequent training phase would unfreeze all the layers and finetune the whole model on the new data.
      """ 
      # track this experiment with wandb: all runs will be sent
      # to the given project name
      with wandb.init(entity=entity, project=project, config=config_defaults) as run:
          # Copy config to variable to make accessing properties easier
          cfg = wandb.config

          # create train and validation data generators
          train_datagen = ImageDataGenerator(
              rescale=1. / 255,
              shear_range=0.2,
              zoom_range=0.2,
              horizontal_flip=True)
          val_datagen = ImageDataGenerator(rescale=1. / 255)

          train_generator = train_datagen.flow_from_directory(
            train_dir,
            target_size=(cfg.img_width, cfg.img_height),
            batch_size=cfg.batch_size,
            class_mode='categorical')

          val_generator = val_datagen.flow_from_directory(
            val_dir,
            target_size=(cfg.img_width, cfg.img_height),
            batch_size=cfg.batch_size,
            class_mode='categorical')

          # instantiate model and callbacks
          model = build_model(cfg.fc_size, cfg.num_classes)
          callbacks = [WandbMetricsLogger(), PRMetrics(val_generator, num_log_batches=cfg.num_log_batches)]

          # train!
          model.fit(
            train_generator,
            steps_per_epoch = cfg.num_train // cfg.batch_size,
            epochs=cfg.pretrain_epochs,
            validation_data=val_generator,
            callbacks = callbacks,
            validation_steps=cfg.num_val // cfg.batch_size)
  
    class PRMetrics(Callback):
      """Custom callback to compute per-class PR, ROC curves, histograms and tables
      at the end of each training epoch
      """
      def __init__(self, generator=None, num_log_batches=1):
        self.generator = generator
        self.num_batches = num_log_batches
        # store full names of classes
        self.class_names = { v: k for k, v in generator.class_indices.items() }
        self.running_data = []

      def on_epoch_end(self, epoch, logs={}):
        # collect validation data and ground truth labels from generator
        val_data, val_labels = zip(*(self.generator[i] for i in range(self.num_batches)))
        val_data, val_labels = np.vstack(val_data), np.vstack(val_labels)

        # use the trained model to generate predictions for the given number
        # of validation data batches (num_batches)
        val_predictions = self.model.predict(val_data)
        ground_truth_class_ids = val_labels.argmax(axis=1)

        # choose which visualizations to log
        # per-class Precision-Recall and ROC curves
        self.log_pr_and_roc(val_predictions, ground_truth_class_ids)
        # average precision (across all 10 classes, only keep last epoch)
        self.log_average_precision_summary(val_predictions, ground_truth_class_ids)
        # composite histograms (compare confidence scores for two classes)
        self.log_composite_histogram(val_predictions)


      def log_composite_histogram(self, val_predictions):
        # Verify these IDs against self.generator.class_indices.
        animal_id, plant_id = 1, 8

        table = wandb.Table(
            data=val_predictions[:, [animal_id, plant_id]].tolist(),
            columns=["animals", "plants"],
        )

        # Log to the existing training run—no nested wandb.init().
        wandb.log({
            "class_scores_best_diff": table,
            "animal_score_histogram": wandb.plot.histogram(
                table,
                value="animals",
                title="Animalia prediction scores",
            ),
            "plant_score_histogram": wandb.plot.histogram(
                table,
                value="plants",
                title="Plantae prediction scores",
            ),
        })

      def log_pr_and_roc(
        self, val_predictions, ground_truth_class_ids
    ):
        # Match class names to prediction-column order.
        labels = [
            self.class_names[i]
            for i in range(val_predictions.shape[1])
        ]

        wandb.log({
            "pr_curve": wandb.plot.pr_curve(
                y_true=ground_truth_class_ids,
                y_probas=val_predictions,
                labels=labels,
                title="Per-class Precision–Recall",
            ),
            "roc_curve": wandb.plot.roc_curve(
                y_true=ground_truth_class_ids,
                y_probas=val_predictions,
                labels=labels,
                title="Per-class ROC",
            ),
        })


      def log_average_precision_summary(
            self, val_predictions, ground_truth
        ):
            binary_ground_truth = label_binarize(
                ground_truth,
                classes=np.arange(val_predictions.shape[1]),
            )

            # Flatten all example/class pairs: micro-averaged PR.
            p_micro, r_micro, _ = precision_recall_curve(
                binary_ground_truth.ravel(),
                val_predictions.ravel(),
            )

            table = wandb.Table(
                data=np.column_stack([p_micro, r_micro]).tolist(),
                columns=["p_m", "r_m"],
            )

            wandb.log({
                "avg_precision": table,
                "avg_precision_pr": wandb.plot.line(
                    table,
                    x="r_m",
                    y="p_m",
                    title="Micro-averaged Precision–Recall",
                ),
            })

    return (pretrain,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    Run the next cell to train our model:
    """)
    return


@app.cell
def _(pretrain):
    pretrain()
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Verify results

    Open the run URL and navigate to the **Custom Charts** panel in Weights & Biases. You should see per-class ROC curves and precision recall curves along with two histograms for the two labels we selected in `log_composite_histogram()`. View the numeric and categoric values used to generate the panels within the **Tables** panel in the Weights & Biases UI.


    ## Next steps

    Try different values for "NUM_TRAIN" and "NUM_EPOCHS". Check how that impacts our plots.
    """)
    return


if __name__ == "__main__":
    app.run()
