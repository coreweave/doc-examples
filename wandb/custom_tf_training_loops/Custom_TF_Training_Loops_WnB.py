# /// script
# dependencies = [
#     "marimo>=0.26.1",
#     "numpy==2.5.5",
#     "pillow==13.0.0",
#     "tensorflow==2.22.0",
#     "wandb[media]==0.32.0",
# ]
# ///

import marimo

__generated_with = "0.25.2"
app = marimo.App(width="full", auto_download=["html"])


@app.cell
def _():
    import marimo as mo
    import subprocess
    import tensorflow as tf
    import numpy as np
    import wandb

    TF_ENABLE_ONEDNN_OPTS=0
    return mo, np, tf, wandb


@app.cell
def _():
    from tensorflow.keras.models import Sequential
    from tensorflow.keras.layers import Conv2D, MaxPooling2D, Dropout, Flatten, Dense

    return Conv2D, Dense, Dropout, Flatten, MaxPooling2D, Sequential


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
                value="custom_tf_training_loops",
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
    ## Define dataset
    """)
    return


@app.cell
def _(tf):
    # Load the FashionMNIST dataset, scale the pixel values
    (X_train, y_train), (X_test, y_test) = tf.keras.datasets.fashion_mnist.load_data()
    X_train = X_train/255.
    X_test = X_test/255.

    print(X_train.shape, X_test.shape, y_train.shape, y_test.shape)
    return X_test, X_train, y_test, y_train


@app.cell
def _():
    # Define the labels of the dataset
    CLASSES=["T-shirt/top","Trouser","Pullover","Dress","Coat",
            "Sandal","Shirt","Sneaker","Bag","Ankle boot"]
    return (CLASSES,)


@app.cell
def _(X_test, X_train):
    # Change the pixel values to float32 and reshape input data
    X_train_1 = X_train.astype('float32').reshape(-1, 28, 28, 1)
    X_test_1 = X_test.astype('float32').reshape(-1, 28, 28, 1)
    return X_test_1, X_train_1


@app.cell
def _(X_test_1, X_train, y_test, y_train):
    print(X_train.shape, X_test_1.shape)
    print(y_train.shape, y_test.shape)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Define model architecture
    """)
    return


@app.cell
def _(CLASSES, Conv2D, Dense, Dropout, Flatten, MaxPooling2D, Sequential):
    # Define utility function for building a basic shallow Convnet
    def get_training_model():
        model = Sequential()
        model.add(Conv2D(16, (5, 5), activation="relu",
            input_shape=(28, 28,1)))
        model.add(MaxPooling2D(pool_size=(2, 2)))
        model.add(Conv2D(32, (5, 5), activation="relu"))
        model.add(MaxPooling2D(pool_size=(2, 2)))
        model.add(Dropout(0.2))
        model.add(Flatten())
        model.add(Dense(128, activation="relu"))
        model.add(Dense(len(CLASSES), activation="softmax"))

        return model

    return (get_training_model,)


@app.cell
def _(tf):
    # Define loass function and optimizer
    loss_func = tf.keras.losses.SparseCategoricalCrossentropy()
    optimizer = tf.keras.optimizers.Adam()
    return loss_func, optimizer


@app.cell
def _(tf):
    # Average the loss across the batch size within an epoch
    train_loss = tf.keras.metrics.Mean(name="train_loss")
    valid_loss = tf.keras.metrics.Mean(name="test_loss")

    # Specify the performance metric
    train_acc = tf.keras.metrics.SparseCategoricalAccuracy(name="train_acc")
    valid_acc = tf.keras.metrics.SparseCategoricalAccuracy(name="valid_acc")
    return train_acc, train_loss, valid_acc, valid_loss


@app.cell
def _(X_test_1, X_train_1, tf, y_test, y_train):
    # Batches of 64
    train_ds = tf.data.Dataset.from_tensor_slices((X_train_1, y_train)).shuffle(100).batch(64)
    test_ds = tf.data.Dataset.from_tensor_slices((X_test_1, y_test)).batch(64)
    return test_ds, train_ds


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Train model
    """)
    return


@app.cell
def _(loss_func, model, optimizer, tf, train_acc, train_loss):
    # Train the model
    @tf.function
    def model_train(features, labels):
        # Define the GradientTape context
        with tf.GradientTape() as tape:
            # Get the probabilities
            predictions = model(features)
            # Calculate the loss
            loss = loss_func(labels, predictions)
        # Get the gradients
        gradients = tape.gradient(loss, model.trainable_variables)
        # Update the weights
        optimizer.apply_gradients(zip(gradients, model.trainable_variables))

        # Update the loss and accuracy
        train_loss(loss)
        train_acc(labels, predictions)

    return (model_train,)


@app.cell
def _(loss_func, model, tf, valid_acc, valid_loss):
    # Validating the model
    @tf.function
    def model_validate(features, labels):
        predictions = model(features)
        v_loss = loss_func(labels, predictions)

        valid_loss(v_loss)
        valid_acc(labels, predictions)

    return (model_validate,)


@app.cell
def _(get_training_model):
    # A shallow Convnet
    model = get_training_model()
    return (model,)


@app.cell
def _(
    entity,
    model_train,
    model_validate,
    project,
    test_ds,
    train_acc,
    train_ds,
    train_loss,
    valid_acc,
    valid_loss,
    wandb,
):
    # Train the model for 5 epochs
    with wandb.init(entity=entity, project=project) as run:
        for epoch in range(5):
            # Run the model through train and test sets respectively
            for (features, labels) in train_ds:
                model_train(features, labels)

            for test_features, test_labels in test_ds:
                model_validate(test_features, test_labels)

            # Grab the results
            (loss, acc) = train_loss.result(), train_acc.result()
            (val_loss, val_acc) = valid_loss.result(), valid_acc.result()

            # Clear the current state of the metrics
            train_loss.reset_state(), train_acc.reset_state()
            valid_loss.reset_state(), valid_acc.reset_state()

            # Local logging
            template = "Epoch {}, loss: {:.3f}, acc: {:.3f}, val_loss: {:.3f}, val_acc: {:.3f}"
            print (template.format(epoch+1,
                                 loss,
                                 acc,
                                 val_loss,
                                 val_acc))

            # Logg to Weights & Biases
            run.log({"train_loss": loss.numpy(),
                       "train_accuracy": acc.numpy(),
                       "val_loss": val_loss.numpy(),
                       "val_accuracy": val_acc.numpy()
            })
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Test set
    """)
    return


@app.cell
def _(CLASSES, X_test_1, entity, model, np, project, wandb):
    # Grab random images from the test and make predictions using model
    with wandb.init(entity=entity, project=project) as run_tests:
        predictions = []
        images = []

        # Pick 25 random image indices
        num_rows_test_data = X_test_1.shape[0]
        random_indices = np.random.choice(num_rows_test_data, size=25)

        for index in random_indices:
            # Get image, reshape
            image = X_test_1[index].reshape(1, 28, 28, 1)

            # Make prediction
            prediction = np.argmax(model(image).numpy(), axis=1)

            # Get label
            prediction = CLASSES[int(prediction[0])]

            # Append results, convert to uint for Pil
            images.append((image*255).astype(np.uint8))
            predictions.append(prediction)

        # Log model prediction and the label
        run_tests.log({'predictions': [wandb.Image(image, caption=prediction) for image, prediction in zip(images, predictions)]})
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### Save model
    """)
    return


@app.cell
def _(model):
    model.save("fashion-mnist-kf-sm.keras")
    return


@app.cell
def _(entity, model, project, tf, wandb):
    with wandb.init(entity=entity, project=project) as run_histogram:

        for layer in model.layers:
            if isinstance(layer, tf.keras.layers.Conv2D) or isinstance(layer, tf.keras.layers.Dense):
                print(layer.get_weights()[0].shape)
                run_histogram.log({"weights": wandb.Histogram(layer.get_weights()[0])})
                run_histogram.summary.update({"weights": wandb.Histogram(layer.get_weights()[0])})
    return


if __name__ == "__main__":
    app.run()
