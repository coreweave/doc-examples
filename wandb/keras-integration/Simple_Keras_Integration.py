# /// script
# dependencies = [
#     "importlib-resources==7.1.0",
#     "marimo>=0.26.1",
#     "matplotlib==3.11.2",
#     "numpy==2.5.5",
#     "pandas==3.1.2",
#     "tensorflow==2.22.1",
#     "tensorflow-datasets==4.9.10",
#     "wandb",
# ]
# ///

import marimo

__generated_with = "0.25.2"
app = marimo.App(width="full")


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    # Keras integration

    This notebook shows how to track two different Keras experiments with Weights & Biases.

    The CIFAR-10 example shows how to record hyperparameters and set up logging for training metrics and model checkpoints. The Fashion-MNIST example adds a custom callback that logs predictions for the same 100 validation images after each epoch, so you can see which mistakes the model fixes over time.
    """)
    return


@app.cell
def _():
    import marimo as mo
    import os
    import random

    import matplotlib.pyplot as plt
    import numpy as np
    import pandas as pd
    import tensorflow as tf
    import tensorflow_datasets as tfds
    import wandb

    from tensorflow import keras
    from tensorflow.keras import layers
    from tensorflow.keras import models
    from tensorflow.keras.datasets import cifar10
    from wandb.integration.keras import WandbMetricsLogger, WandbModelCheckpoint, WandbEvalCallback

    return (
        WandbEvalCallback,
        WandbMetricsLogger,
        WandbModelCheckpoint,
        cifar10,
        keras,
        layers,
        mo,
        models,
        np,
        tf,
        tfds,
        wandb,
    )


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Authenticate with Weights & Biases

    Enter your [Forge API](https://docs.coreweave.com/products/wandb/platform/hosting/iam/api-keys) key in the password field and select **Connect to Weights & Biases**. Keep your key out of the notebook source.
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
    Run the next cell to verify your credentials and list the Weights & Biases accounts and teams you can access.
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
    - A name for your [project](https://docs.coreweave.com/products/wandb/track/project-page#projects). The default project is `keras-demo`.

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
                value="keras-demo",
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
    ## CIFAR-10

    ### Retrieve and prepare the dataset

    Load CIFAR-10 with `cifar10.load_data()`. Keep every fifth training example and divide the pixel values in both splits by 255 to scale them to `[0, 1]`.
    """)
    return


@app.cell
def _(cifar10):
    (x_train, y_train), (x_test, y_test) = cifar10.load_data()

    # Subsetting train data and normalizing to [0., 1.]
    x_train, x_test = x_train[::5] / 255., x_test / 255.
    y_train = y_train[::5]

    CLASS_NAMES = ["airplane", "automobile", "bird", "cat",
                   "deer", "dog", "frog", "horse", "ship", "truck"]

    print('Shape of x_train: ', x_train.shape)
    print('Shape of y_train: ', y_train.shape)
    print('Shape of x_test: ', x_test.shape)
    print('Shape of y_test: ', y_test.shape)
    return CLASS_NAMES, x_test, x_train, y_test, y_train


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### Define the model

    Build a convolutional neural network (CNN) for 32 × 32 color images. It uses convolutions and max pooling to extract features, then a softmax layer to predict probabilities for the 10 classes.
    """)
    return


@app.cell
def _(CLASS_NAMES, keras):
    def Model():
      inputs = keras.layers.Input(shape=(32, 32, 3))

      x = keras.layers.Conv2D(filters=32, kernel_size=(3, 3), activation='relu')(inputs)
      x = keras.layers.Conv2D(filters=32, kernel_size=(3, 3), activation='relu')(x)
      x = keras.layers.MaxPooling2D(pool_size=2)(x)

      x = keras.layers.Conv2D(filters=32, kernel_size=(3, 3), activation='relu')(x)
      x = keras.layers.Conv2D(filters=32, kernel_size=(3, 3), activation='relu')(x)

      x = keras.layers.GlobalAveragePooling2D()(x)

      x = keras.layers.Dense(128, activation='relu')(x)
      x = keras.layers.Dense(32, activation='relu')(x)
  
      outputs = keras.layers.Dense(len(CLASS_NAMES), activation='softmax')(x)

      return keras.models.Model(inputs=inputs, outputs=outputs)

    return (Model,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### Configure the training run

    Pass `experiment_config` to `wandb.init()` to record the model architecture, dataset, and training settings. The notebook uses the configured learning rate and loss function to compile the model. The training cell reads the epoch count and batch size from the same configuration.
    """)
    return


@app.cell
def _(Model, entity, project, tf, wandb):
    experiment_config = {
        "learning_rate": 0.005,
        "epochs": 5,
        "batch_size": 1024,
        "loss_function": "sparse_categorical_crossentropy",
        "architecture": "CNN",
        "dataset": "CIFAR-10"
    }

    # Initialize wandb with your project name
    with wandb.init(entity=entity, project=project, config=experiment_config) as run:
        config = wandb.config  # We'll use this to configure our experiment

        # Initialize model like you usually do.
        tf.keras.backend.clear_session()
        model = Model()
        model.summary()

        # Compile model like you usually do.
        # Notice that we use config, so our metadata matches what gets executed
        optimizer = tf.keras.optimizers.Adam(config.learning_rate) 
        model.compile(optimizer, config.loss_function, metrics=['acc'])
    return config, model


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### Train with Weights & Biases callbacks

    Keras callbacks let you log results and save models during `model.fit()`. At the end of each epoch, `WandbMetricsLogger` records training and validation metrics, and `WandbModelCheckpoint` saves a `.keras` file and logs it as a model artifact. [Keras callbacks](https://keras.io/api/callbacks/).
    """)
    return


@app.cell
def _(
    WandbMetricsLogger,
    WandbModelCheckpoint,
    config,
    model,
    x_test,
    x_train,
    y_test,
    y_train,
):
    # Add WandbMetricsLogger to log metrics and WandbModelCheckpoint to log model checkpoints
    _wandb_callbacks = [WandbMetricsLogger(), WandbModelCheckpoint(filepath='my_model_{epoch:02d}.keras')]

    model.fit(x_train, y_train, epochs=config.epochs, batch_size=config.batch_size, validation_data=(x_test, y_test),
              callbacks=_wandb_callbacks)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### Log the CIFAR-10 error rate

    After training, use `model.evaluate()` to compute loss and accuracy on the CIFAR-10 test split. The cell prints and logs the error percentage, `(1 - accuracy) * 100`, in a separate run named `test_set_metrics`. Training uses the same split for validation.
    """)
    return


@app.cell
def _(entity, model, project, wandb, x_test, y_test):
    with wandb.init(entity=entity, project=project, name="test_set_metrics") as run_test_set:

        loss, accuracy = model.evaluate(x_test, y_test)
        print('Test Error Rate: ', round((1 - accuracy) * 100, 2))

        # Log the error percentage to the evaluation run.
        run_test_set.log({'Test Error Rate': round((1 - accuracy) * 100, 2)})
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Fashion-MNIST

    This example trains a separate image classifier using a frozen, ImageNet-pretrained MobileNetV2 backbone.

    ### Log individual predictions with a custom callback

    `WandbEvalCallback` is an abstract base class that creates Weights & Biases Tables and logs them as artifacts. The subclass `WandbClsEvalCallback` fills in the tables by implementing two methods.

    - `add_ground_truth()` records the images and class IDs for the first 100 validation examples before training starts.
    - `add_model_predictions()` runs inference on the same images after each epoch and records each image, its true class, and the model's top prediction.

    The validation loader preserves the order of examples so each prediction lines up with the right image and label. The prediction tables reuse references to the images saved in the dataset artifact.
    """)
    return


@app.cell
def _(WandbEvalCallback, np, tf, wandb):
    class WandbClsEvalCallback(WandbEvalCallback):
        def __init__(
            self, validloader, data_table_columns, pred_table_columns, num_samples=100
        ):
            super().__init__(data_table_columns, pred_table_columns)

            self.val_data = validloader.unbatch().take(num_samples)

        def add_ground_truth(self, logs=None):
            for idx, (image, label) in enumerate(self.val_data):
                self.data_table.add_data(
                    idx,
                    wandb.Image(image),
                    np.argmax(label, axis=-1)
                )

        def add_model_predictions(self, epoch, logs=None):
            # Get predictions
            preds = self._inference()
            table_idxs = self.data_table_ref.get_index()

            for idx in table_idxs:
                pred = preds[idx]
                self.pred_table.add_data(
                    epoch,
                    self.data_table_ref.data[idx][0],
                    self.data_table_ref.data[idx][1],
                    self.data_table_ref.data[idx][2],
                    pred
                )

        def _inference(self):
          preds = []
          for image, label in self.val_data:
              pred = self.model(tf.expand_dims(image, axis=0))
              argmax_pred = tf.argmax(pred, axis=-1).numpy()[0]
              preds.append(argmax_pred)
  
          return preds

    return (WandbClsEvalCallback,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### Define the data loaders

    Define `get_dataloader()` to extract images and convert class IDs to one-hot labels. The helper shuffles the training split. It groups examples into batches for both splits and prefetches upcoming batches.
    """)
    return


@app.cell
def _(configs, tf):
    AUTOTUNE = tf.data.AUTOTUNE

    def parse_data(example):
        # Get image
        image = example["image"]
        # image = tf.image.convert_image_dtype(image, dtype=tf.float32)

        # Get label
        label = example["label"]
        label = tf.one_hot(label, depth=configs["num_classes"])

        return image, label


    def get_dataloader(ds, configs, dataloader_type="train"):
        dataloader = ds.map(parse_data, num_parallel_calls=AUTOTUNE)

        if dataloader_type=="train":
            dataloader = dataloader.shuffle(configs["shuffle_buffer"])
  
        dataloader = (
            dataloader
            .batch(configs["batch_size"])
            .prefetch(AUTOTUNE)
        )

        return dataloader

    return (get_dataloader,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### Configure the experiment

    The configuration sets the input shape, class count, batch size, and number of epochs. Weights & Biases also records `learning_rate` and `earlystopping_patience` as metadata. The training code uses Adam's default learning rate and a fixed 10-epoch schedule.
    """)
    return


@app.cell
def _():
    configs = dict(
        num_classes = 10,
        shuffle_buffer = 1024,
        batch_size = 64,
        image_size = 28,
        image_channels = 1,
        earlystopping_patience = 3,
        learning_rate = 1e-3,
        epochs = 10
    )
    return (configs,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### Load Fashion-MNIST

    Load the `train` and `test` splits with TensorFlow Datasets. Use `train` to fit the model and `test` as the validation split. Each example is a 28 × 28 grayscale image from one of 10 fashion categories. [Fashion-MNIST dataset](https://www.tensorflow.org/datasets/catalog/fashion_mnist).
    """)
    return


@app.cell
def _(tfds):
    train_ds, valid_ds = tfds.load('fashion_mnist', split=['train', 'test'])
    return train_ds, valid_ds


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    Use `get_dataloader()` to build `trainloader` and `validloader`. Keras computes validation metrics over the full validation split.
    """)
    return


@app.cell
def _(configs, get_dataloader, train_ds, valid_ds):
    trainloader = get_dataloader(train_ds, configs)
    validloader = get_dataloader(valid_ds, configs, dataloader_type="valid")
    return trainloader, validloader


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### Define the model

    Use transfer learning with MobileNetV2. Set `include_top=False` to omit the ImageNet classification head and `backbone.trainable = False` to freeze the pretrained weights.

    The model resizes each grayscale image to 32 × 32 and uses a trainable convolution to produce three channels for the backbone. Global average pooling summarizes the backbone's features, and a trainable dense layer predicts probabilities for the 10 Fashion-MNIST classes.
    """)
    return


@app.cell
def _(layers, models, tf):
    def get_model(configs):
        backbone = tf.keras.applications.mobilenet_v2.MobileNetV2(weights='imagenet', include_top=False)
        backbone.trainable = False

        inputs = layers.Input(shape=(configs["image_size"], configs["image_size"], configs["image_channels"]))
        resize = layers.Resizing(32, 32)(inputs)
        neck = layers.Conv2D(3, (3,3), padding="same")(resize)
        preprocess_input = tf.keras.applications.mobilenet.preprocess_input(neck)

        x = backbone(preprocess_input)
        x = layers.GlobalAveragePooling2D()(x)
        outputs = layers.Dense(configs["num_classes"], activation="softmax")(x)

        return models.Model(inputs=inputs, outputs=outputs)

    return (get_model,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    Build the model and inspect `base_model.summary()` for layer shapes and parameter counts. The input convolution and dense classifier account for the trainable parameters. The frozen MobileNetV2 backbone accounts for the non-trainable parameters.
    """)
    return


@app.cell
def _(configs, get_model, tf):
    tf.keras.backend.clear_session()

    base_model = get_model(configs)
    base_model.summary()
    return (base_model,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    Compile with Adam and categorical cross-entropy for the one-hot labels. Accuracy checks the highest-scoring class. Top-5 accuracy checks whether the true class is among the five highest-scoring classes.
    """)
    return


@app.cell
def _(base_model, tf):
    base_model.compile(
        optimizer='adam', 
        loss='categorical_crossentropy', 
        metrics=['accuracy',tf.keras.metrics.TopKCategoricalAccuracy(k=5, name='top@5_accuracy')]
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### Train the model

    Let's train the model. The metrics logger records training metrics at 10-batch intervals and logs a summary after each epoch. The checkpoint callback saves the model after each epoch, and `WandbClsEvalCallback` logs a new version of the prediction table. View the values logged, tracked in your Weights & Biases project.
    """)
    return


@app.cell
def _(
    WandbClsEvalCallback,
    WandbMetricsLogger,
    WandbModelCheckpoint,
    base_model,
    configs,
    entity,
    project,
    trainloader,
    validloader,
    wandb,
):
    with wandb.init(entity=entity, project=project, config=configs) as run_1:
        _wandb_callbacks = [WandbMetricsLogger(log_freq=10), WandbModelCheckpoint(filepath='my_model_{epoch:02d}.keras'),
                            WandbClsEvalCallback(validloader, data_table_columns=['idx', 'image', 'ground_truth'],
                                                 pred_table_columns=['epoch', 'idx', 'image', 'ground_truth', 'prediction'])]

        base_model.fit(trainloader, epochs=configs['epochs'], validation_data=validloader, callbacks=_wandb_callbacks)
    return


if __name__ == "__main__":
    app.run()
