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

    This notebook shows how to integrate Weights & Biases with your Keras code to add experiment tracking to your pipeline.

    The first half of the notebook shows how to train a CIFAR-10 classifier and logs its hyperparameters, metrics, and model checkpoints. The second half of the notebook shows how to train a Fashion-MNIST classifier and uses a custom callback to log predictions for the same 100 validation images after each epoch,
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
    - A name for your [project](https://docs.coreweave.com/products/wandb/track/project-page#projects).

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
                value="artifacts-ttl-demo",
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
    return (project,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## CIFAR10

    ### Retrieve and prepare the dataset

    Let's download into memory the CIFAR-10 dataset. We will use TensorFlow's cifar10 to accomplish this:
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

    We define a standard CNN (with convolution and max-pooling) using Keras.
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
    ### Train the model

    Let's train the model defined in the previous cell. We want to remember what parameters we used for training the model, so let's define those values in a dictionary and pass that dictionary to Weights & Biases. To do this, we'll pass our dictionary to the config parameter to `wandb.init()`
    """)
    return


@app.cell
def _(Model, project, tf, wandb):
    experiment_config = {
        "learning_rate": 0.005,
        "epochs": 5,
        "batch_size": 1024,
        "loss_function": "sparse_categorical_crossentropy",
        "architecture": "CNN",
        "dataset": "CIFAR-10"
    }

    # Initialize wandb with your project name
    with wandb.init(project=project, config=experiment_config) as run:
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
    Keras has several [callbacks system](https://keras.io/api/callbacks/) that enables users to separate model definition and the core training logic from other behaviors that occur during training and testing.

    For our use case, we'll pass the Weights & Biases `WandbMetricsLogger` and `WandbModelCheckpoint` to `model.fit`:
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
    ### Log test metrics

    Let's evaluate the test set and log the loss and accuracy to Weights & Biases:
    """)
    return


@app.cell
def _(model, wandb, x_test, y_test):
    with wandb.init(name="test_set_metrics") as run_test_set:

        loss, accuracy = model.evaluate(x_test, y_test)
        print('Test Error Rate: ', round((1 - accuracy) * 100, 2))
    
        # With wandb.log, we can easily pass in metrics as key-value pairs.
        run_test_set.log({'Test Error Rate': round((1 - accuracy) * 100, 2)})
    return


@app.cell
def _():
    # ## Log ...

    # The `WandbEvalCallback` is an abstract base class to build Keras callbacks for primarily model prediction visualization and secondarily dataset visualization.

    # This is a dataset and task agnostic abstract callback. To use this, inherit from this base callback class and implement the `add_ground_truth` and `add_model_prediction` methods.

    # The `WandbEvalCallback` is a utility class that provides helpful methods to:

    # - create data and prediction `wandb.Table` instances,
    # - log data and prediction Tables as `wandb.Artifact`,
    # - logs the data table `on_train_begin`,
    # - logs the prediction table `on_epoch_end`.

    # As an example, we have implemented `WandbClsEvalCallback` below for an image classification task. This example callback:
    # - logs the validation data (`data_table`) to W&B,
    # - performs inference and logs the prediction (`pred_table`) to W&B on every epoch end.
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Fashion MNIST

    In this section, we create a Fashion-MNIST classifier for clothing images, using a frozen, pretrained `MobileNetV2` model.

    To do this, we will define a custom callback class that logs the images and true labels for the validation examples, then logs the model’s predictions for those same images after each epoch. That lets you see which individual mistakes the model fixes as training progresses.

    > Tip: The `WandbEvalCallback` is an abstract base class to build Keras callbacks for primarily model prediction visualization and secondarily dataset visualization.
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
    Create Dataset processing and Dataloaders functions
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
    Function that retrieves the pretrained MobileNetV2 model:
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    Set our config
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
    ### Retrieve dataset

    Let's download the Fashion MNIST data. We will use TensorFlow's `tfds` to do this:
    """)
    return


@app.cell
def _(tfds):
    train_ds, valid_ds = tfds.load('fashion_mnist', split=['train', 'test'])
    return train_ds, valid_ds


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    During training we will use a dataloader to stream our dataset in batches. The following cell uses TensorFlow's `dataloader()` to do this for us:

    > DataLoaders are essential for working with large datasets. Instead of forcing your computer to hold everything in memory at once, they pull small chunks of data from disk on the fly and feed them to your model in manageable batches.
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
    ### Define model

    For this experiment, we will use transfer learning to train our dataset using the `MobileNetV2` as our base model. To do this, we will use TensorFlow to retrieve `MovileNetV2`.

    When we retrieve the model, we set `include_top=False` to tell TensorFlow to remove the last layers (the portion of the model that does classification) of the model. Then, we set the returned model object's trainable property to False (`model.trainable = False`) to freeze the base convolutional model.

    These two steps enable us to define our own claasification layer and ensure that the base model (that learned basic image attributes) weights are not modified during training.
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
    Let's call our `get_model()` function. We can check that we properly froze and added our own layers by looking the model's summary method. Note two things:

    1. The last two layers consist of GlobalAveragePooling2D and Dense. These are the layers we defined in the previous cell.
    2. There are both trainable and non-trainable parameters. There are ~50KB of trainable parameters and ~ 2.3MB of non-trainable parameters. This makes sense since we are only training the last few layers of the base model.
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
    Let's compile the model. In this step, we specify the optimizer and loss function we want to use:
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

    The next cell trains the model. During training, we use the custom callback class, `WandbClsEvalCallback`, defined in an earlier cell:
    """)
    return


@app.cell
def _(
    WandbClsEvalCallback,
    WandbMetricsLogger,
    WandbModelCheckpoint,
    base_model,
    configs,
    trainloader,
    validloader,
    wandb,
):
    with wandb.init(project='my-keras-project', config=configs) as run_1:
        _wandb_callbacks = [WandbMetricsLogger(log_freq=10), WandbModelCheckpoint(filepath='my_model_{epoch:02d}.keras'),
                            WandbClsEvalCallback(validloader, data_table_columns=['idx', 'image', 'ground_truth'],
                                                 pred_table_columns=['epoch', 'idx', 'image', 'ground_truth', 'prediction'])]

        base_model.fit(trainloader, epochs=configs['epochs'], validation_data=validloader, callbacks=_wandb_callbacks)
    return


if __name__ == "__main__":
    app.run()
