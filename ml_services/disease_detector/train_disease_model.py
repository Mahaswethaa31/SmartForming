"""
Plant Disease Detection Model Training Script

This script trains a MobileNetV2 model for plant disease detection.
Can work with PlantVillage dataset or generate sample data for testing.

Dataset: Download PlantVillage from https://www.kaggle.com/datasets/emmarex/plantdisease
Extract to: ../../data/raw/plantvillage/

Or use: https://github.com/spMohanty/PlantVillage-Dataset
"""

import tensorflow as tf
from tensorflow import keras
from tensorflow.keras import layers
from tensorflow.keras.applications import MobileNetV2, EfficientNetB0
from tensorflow.keras.preprocessing.image import ImageDataGenerator
import numpy as np
import os
import json
from pathlib import Path
import urllib.request
import zipfile
import shutil

print(f"TensorFlow version: {tf.__version__}")
print(f"GPU Available: {tf.config.list_physical_devices('GPU')}")

def generate_sample_images(output_dir, num_samples_per_class=50):
    """Generate sample images for testing if dataset not available"""
    print("Generating sample images for training...")
    
    # Create sample disease classes
    classes = [
        "Apple___Apple_scab",
        "Apple___healthy",
        "Corn___Common_rust",
        "Corn___healthy",
        "Grape___Black_rot",
        "Grape___healthy",
        "Potato___Early_blight",
        "Potato___Late_blight",
        "Potato___healthy",
        "Tomato___Early_blight",
        "Tomato___Late_blight",
        "Tomato___healthy"
    ]
    
    os.makedirs(output_dir, exist_ok=True)
    
    for class_name in classes:
        class_dir = os.path.join(output_dir, class_name)
        os.makedirs(class_dir, exist_ok=True)
        
        # Generate simple colored images as placeholders
        for i in range(num_samples_per_class):
            # Create a simple image (224x224 RGB)
            img_array = np.random.randint(0, 255, (224, 224, 3), dtype=np.uint8)
            
            # Add some pattern based on class (for variety)
            if 'healthy' in class_name:
                img_array[:, :, 1] = np.clip(img_array[:, :, 1] + 30, 0, 255)  # More green
            else:
                img_array[:, :, 0] = np.clip(img_array[:, :, 0] + 30, 0, 255)  # More red/brown
            
            # Save as image
            from PIL import Image
            img = Image.fromarray(img_array)
            img_path = os.path.join(class_dir, f"sample_{i:04d}.jpg")
            img.save(img_path)
        
        print(f"Generated {num_samples_per_class} samples for {class_name}")
    
    print(f"✅ Generated sample dataset at {output_dir}")
    return classes

def main():
    # Dataset paths - try multiple locations
    possible_paths = [
        '../../PlantVillage',  # User's specified path
        '../../data/raw/plantvillage',  # Standard location
        '../PlantVillage',  # Alternative
        './PlantVillage'  # Current directory
    ]
    
    data_dir = None
    use_sample_data = False
    
    # Find the dataset
    for path in possible_paths:
        abs_path = os.path.abspath(path)
        if os.path.exists(abs_path):
            data_dir = abs_path
            print(f"✅ Dataset found at {data_dir}")
            break
    
    if data_dir is None:
        # Try absolute path - check both root and nested PlantVillage folder
        abs_paths = [
            r"C:\Users\farha\OneDrive\Desktop\Documents\new_project_satyabama\PlantVillage",
            r"C:\Users\farha\OneDrive\Desktop\Documents\new_project_satyabama\PlantVillage\PlantVillage"
        ]
        for abs_path in abs_paths:
            if os.path.exists(abs_path):
                # Check if this path has actual disease folders (not nested)
                subdirs = [d for d in os.listdir(abs_path) 
                          if os.path.isdir(os.path.join(abs_path, d)) and not d.startswith('.')]
                if len(subdirs) > 0:
                    data_dir = abs_path
                    print(f"✅ Dataset found at {data_dir}")
                    print(f"   Found {len(subdirs)} disease classes")
                    break
    
    if data_dir is None:
        print(f"⚠️  Dataset not found in any standard location")
        print("Generating sample data for training...")
        data_dir = './sample_data'
        classes = generate_sample_images(data_dir, num_samples_per_class=30)
        use_sample_data = True
    else:
        # List directories (each should be a disease class)
        classes = [d for d in os.listdir(data_dir) 
                  if os.path.isdir(os.path.join(data_dir, d)) and not d.startswith('.')]
        print(f"Found {len(classes)} classes")
    
    if len(classes) == 0:
        print("❌ No classes found. Cannot train model.")
        return
    
    # Parameters
    IMG_SIZE = 224
    BATCH_SIZE = 32
    VALIDATION_SPLIT = 0.2
    
    # Adjust epochs based on dataset size
    if use_sample_data:
        EPOCHS = 10  # More epochs even for sample data
        print("⚠️  WARNING: Using sample data. Model accuracy will be limited.")
        print("   For best results, download PlantVillage dataset from:")
        print("   https://www.kaggle.com/datasets/emmarex/plantdisease")
    else:
        EPOCHS = 30  # More epochs for real dataset to ensure good training
    
    print(f"\nTraining Parameters:")
    print(f"  Image Size: {IMG_SIZE}x{IMG_SIZE}")
    print(f"  Batch Size: {BATCH_SIZE}")
    print(f"  Epochs: {EPOCHS}")
    print(f"  Classes: {len(classes)}")
    
    # Enhanced data augmentation for better generalization
    train_datagen = ImageDataGenerator(
        rescale=1./255,
        rotation_range=40,  # Increased rotation
        width_shift_range=0.3,
        height_shift_range=0.3,
        shear_range=0.2,  # Added shear transformation
        zoom_range=0.3,
        horizontal_flip=True,
        vertical_flip=True,  # Added vertical flip
        brightness_range=[0.7, 1.3],  # Brightness variation
        fill_mode='nearest',
        validation_split=VALIDATION_SPLIT
    )
    
    # Validation data generator (no augmentation)
    val_datagen = ImageDataGenerator(
        rescale=1./255,
        validation_split=VALIDATION_SPLIT
    )
    
    print("\nLoading training data...")
    train_generator = train_datagen.flow_from_directory(
        data_dir,
        target_size=(IMG_SIZE, IMG_SIZE),
        batch_size=BATCH_SIZE,
        class_mode='categorical',
        subset='training',
        shuffle=True
    )
    
    print("Loading validation data...")
    val_generator = val_datagen.flow_from_directory(
        data_dir,
        target_size=(IMG_SIZE, IMG_SIZE),
        batch_size=BATCH_SIZE,
        class_mode='categorical',
        subset='validation',
        shuffle=False
    )
    
    NUM_CLASSES = train_generator.num_classes
    print(f"\n✅ Number of classes: {NUM_CLASSES}")
    print(f"✅ Training samples: {train_generator.samples}")
    print(f"✅ Validation samples: {val_generator.samples}")
    
    # Build model with transfer learning using MobileNetV2
    print("\nBuilding model with MobileNetV2 (Transfer Learning)...")
    base_model = MobileNetV2(
        input_shape=(IMG_SIZE, IMG_SIZE, 3),
        include_top=False,
        weights='imagenet',
        alpha=1.0,  # Width multiplier for MobileNetV2
        pooling=None  # We'll add our own pooling
    )
    
    # Freeze base model initially for feature extraction
    base_model.trainable = False
    
    # Enhanced classification head with better architecture
    model = keras.Sequential([
        base_model,
        layers.GlobalAveragePooling2D(),
        layers.BatchNormalization(),
        layers.Dropout(0.4),
        layers.Dense(512, activation='relu', kernel_regularizer=keras.regularizers.l2(0.01)),
        layers.BatchNormalization(),
        layers.Dropout(0.4),
        layers.Dense(256, activation='relu', kernel_regularizer=keras.regularizers.l2(0.01)),
        layers.BatchNormalization(),
        layers.Dropout(0.3),
        layers.Dense(128, activation='relu', kernel_regularizer=keras.regularizers.l2(0.01)),
        layers.Dropout(0.2),
        layers.Dense(NUM_CLASSES, activation='softmax', name='predictions')
    ])
    
    # Use learning rate schedule
    initial_learning_rate = 0.001
    lr_schedule = keras.optimizers.schedules.ExponentialDecay(
        initial_learning_rate,
        decay_steps=1000,
        decay_rate=0.96,
        staircase=True
    )
    
    model.compile(
        optimizer=keras.optimizers.Adam(learning_rate=initial_learning_rate),
        loss='categorical_crossentropy',
        metrics=['accuracy']  # Add top-3 accuracy for better evaluation
    )
    
    print("\nModel Summary:")
    model.summary()
    
    # Callbacks for better training
    from tensorflow.keras.callbacks import ModelCheckpoint, EarlyStopping, ReduceLROnPlateau
    
    callbacks = [
        ModelCheckpoint(
            filepath=os.path.join('models', 'disease_model_best.h5'),
            monitor='val_accuracy',
            save_best_only=True,
            mode='max',
            verbose=1
        ),
        EarlyStopping(
            monitor='val_accuracy',
            patience=5,
            restore_best_weights=True,
            verbose=1
        ),
        ReduceLROnPlateau(
            monitor='val_loss',
            factor=0.5,
            patience=3,
            min_lr=1e-7,
            verbose=1
        )
    ]
    
    # Train model
    print(f"\n{'='*50}")
    print("Training model (Phase 1: Feature Extraction)...")
    print(f"{'='*50}\n")
    
    history = model.fit(
        train_generator,
        epochs=EPOCHS,
        validation_data=val_generator,
        verbose=1,
        callbacks=callbacks
    )
    
    # Fine-tuning: Unfreeze some layers for better accuracy
    if not use_sample_data:  # Only fine-tune with real data
        print(f"\n{'='*50}")
        print("Fine-tuning model (Phase 2: Fine-tuning)...")
        print(f"{'='*50}\n")
        
        # Unfreeze top layers of base model
        base_model.trainable = True
        # Freeze bottom layers, unfreeze top layers
        # Unfreeze last 50 layers for better fine-tuning
        for layer in base_model.layers[:-50]:  # Freeze all but last 50 layers
            layer.trainable = False
        
        # Recompile with lower learning rate for fine-tuning
        model.compile(
            optimizer=keras.optimizers.Adam(learning_rate=5e-5),  # Lower LR for fine-tuning
            loss='categorical_crossentropy',
            metrics=['accuracy']  # Use standard accuracy metric
        )
        
        # Fine-tuning callbacks
        fine_tune_callbacks = [
            ModelCheckpoint(
                filepath=os.path.join('models', 'disease_model_finetuned.h5'),
                monitor='val_accuracy',
                save_best_only=True,
                mode='max',
                verbose=1,
                save_weights_only=False
            ),
            EarlyStopping(
                monitor='val_accuracy',
                patience=5,  # Increased patience
                restore_best_weights=True,
                verbose=1
            ),
            ReduceLROnPlateau(
                monitor='val_loss',
                factor=0.3,  # More aggressive reduction
                patience=3,
                min_lr=1e-7,
                verbose=1,
                cooldown=2
            )
        ]
        
        # Continue training with fine-tuning
        history_fine = model.fit(
            train_generator,
            epochs=15,  # More epochs for fine-tuning
            validation_data=val_generator,
            verbose=1,
            callbacks=fine_tune_callbacks
        )
    
    # Evaluate model
    print(f"\n{'='*50}")
    print("Evaluating model...")
    print(f"{'='*50}\n")
    
    test_loss, test_accuracy = model.evaluate(val_generator)
    print(f"\n✅ Test Accuracy: {test_accuracy:.4f}")
    print(f"✅ Test Loss: {test_loss:.4f}")
    
    # Save model
    models_dir = 'models'
    os.makedirs(models_dir, exist_ok=True)
    
    model_path = os.path.join(models_dir, 'disease_model.h5')
    model.save(model_path)
    print(f"\n✅ Model saved to {model_path}")
    
    # Save class labels
    class_labels = {v: k for k, v in train_generator.class_indices.items()}
    labels_path = os.path.join(models_dir, 'class_labels.json')
    with open(labels_path, 'w') as f:
        json.dump(class_labels, f, indent=2)
    print(f"✅ Class labels saved to {labels_path}")
    
    # Print class mapping
    print(f"\n{'='*50}")
    print("Class Labels Mapping:")
    print(f"{'='*50}")
    for idx, name in sorted(class_labels.items()):
        print(f"  {idx}: {name}")
    
    print(f"\n{'='*50}")
    print("✅ Model training complete!")
    print(f"{'='*50}")
    print("\nNext steps:")
    print("1. Restart the disease detection ML service")
    print("2. The model will be automatically loaded")
    print("3. Test disease detection with leaf images")

if __name__ == "__main__":
    main()

