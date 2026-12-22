"""MobileNetV2 transfer-learning model for tomato leaf classification."""
import tensorflow as tf
from tensorflow.keras import layers, models

import config


def build_model(pretrained: bool = True) -> tf.keras.Model:
    """MobileNetV2 (alpha=0.5, 128x128) + small classifier head.

    Input is a raw RGB image in 0-255. Scaling and data augmentation are part of
    the model, so the same file works for training and for the web app.
    """
    base = tf.keras.applications.MobileNetV2(
        input_shape=(config.IMG_SIZE, config.IMG_SIZE, 3),
        alpha=config.MOBILENET_ALPHA, include_top=False, weights=None, name="mobilenetv2_base",
    )
    if pretrained:
        base.load_weights(str(config.WEIGHTS_PATH))   # ImageNet weights
    base.trainable = False

    inputs = layers.Input((config.IMG_SIZE, config.IMG_SIZE, 3), name="image")
    x = layers.RandomFlip("horizontal_and_vertical")(inputs)      # augmentation (train only)
    x = layers.RandomRotation(0.15)(x)
    x = layers.RandomZoom(0.15)(x)
    x = layers.RandomBrightness(0.2, value_range=(0, 255))(x)
    x = layers.RandomContrast(0.2)(x)
    x = layers.Rescaling(1 / 127.5, offset=-1)(x)                 # MobileNetV2 expects [-1, 1]
    x = base(x, training=False)
    x = layers.GlobalAveragePooling2D()(x)
    x = layers.Dropout(0.3)(x)
    outputs = layers.Dense(len(config.CLASS_NAMES), activation="softmax", name="probabilities")(x)
    return models.Model(inputs, outputs, name="leafcare_mobilenetv2")


def set_finetune(model: tf.keras.Model, last_layers: int = 100):
    """Unfreeze the last layers of the backbone (BatchNorm layers stay frozen)."""
    base = model.get_layer("mobilenetv2_base")
    base.trainable = True
    for layer in base.layers[:-last_layers]:
        layer.trainable = False
    for layer in base.layers:
        if isinstance(layer, layers.BatchNormalization):
            layer.trainable = False
