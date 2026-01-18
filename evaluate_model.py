import os
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.metrics import confusion_matrix, classification_report, precision_recall_fscore_support
from tensorflow.keras.preprocessing.image import ImageDataGenerator
from tensorflow.keras.models import load_model

# === 1. CONFIGURATION ===
MODEL_PATH = 'plant_disease_model.h5'
TEST_DIR = 'D:/plant-disease-detection/dataset/test'  # <-- Make sure this path is correct
SAVE_DIR = 'graphs'
IMAGE_SIZE = (128, 128)
BATCH_SIZE = 32

# === 2. CREATE SAVE DIRECTORY ===
os.makedirs(SAVE_DIR, exist_ok=True)

# === 3. LOAD MODEL ===
model = load_model(MODEL_PATH)

# === 4. LOAD TEST DATA ===
datagen = ImageDataGenerator(rescale=1. / 255)
test_gen = datagen.flow_from_directory(
    TEST_DIR,
    target_size=IMAGE_SIZE,
    batch_size=BATCH_SIZE,
    class_mode='categorical',
    shuffle=False
)

# === 5. PREDICT ===
true_labels = test_gen.classes
class_names = list(test_gen.class_indices.keys())
pred_probs = model.predict(test_gen)
pred_labels = np.argmax(pred_probs, axis=1)

# === 6. CONFUSION MATRIX ===
cm = confusion_matrix(true_labels, pred_labels)
plt.figure(figsize=(14, 12))
sns.heatmap(cm, annot=True, fmt="d", xticklabels=class_names, yticklabels=class_names, cmap='YlGnBu')
plt.title('Confusion Matrix')
plt.xlabel('Predicted')
plt.ylabel('True')
plt.tight_layout()
plt.savefig(f"{SAVE_DIR}/confusion_matrix.png")
plt.show(block=False)
plt.pause(3)
plt.close()

# === 7. CLASSIFICATION REPORT + F1 SCORE BAR CHART ===
print("\nClassification Report:\n")
print(classification_report(true_labels, pred_labels, target_names=class_names))

precision, recall, f1, _ = precision_recall_fscore_support(true_labels, pred_labels)
x = np.arange(len(class_names))
plt.figure(figsize=(16, 6))
plt.bar(x - 0.2, precision, 0.2, label='Precision', color='teal')
plt.bar(x, recall, 0.2, label='Recall', color='orange')
plt.bar(x + 0.2, f1, 0.2, label='F1 Score', color='green')
plt.xticks(x, class_names, rotation=90)
plt.title('Precision, Recall, and F1 Score per Class')
plt.legend()
plt.tight_layout()
plt.savefig(f"{SAVE_DIR}/f1_precision_recall.png")
plt.show(block=False)
plt.pause(3)
plt.close()

# === 8. CONFIDENCE DISTRIBUTION HISTOGRAM ===
confidences = np.max(pred_probs, axis=1)
plt.figure(figsize=(10, 5))
plt.hist(confidences, bins=20, color='skyblue', edgecolor='black')
plt.title('Prediction Confidence Distribution')
plt.xlabel('Confidence Score')
plt.ylabel('Number of Predictions')
plt.grid(True)
plt.tight_layout()
plt.savefig(f"{SAVE_DIR}/confidence_distribution.png")
plt.show(block=False)
plt.pause(3)
plt.close()

# === 9. SAMPLE PREDICTION VISUALIZATION ===
filenames = test_gen.filenames
plt.figure(figsize=(12, 12))
for i in range(9):
    img_batch, label_batch = test_gen[i]
    img = img_batch[0]
    label = np.argmax(label_batch[0])
    pred = np.argmax(model.predict(np.expand_dims(img, axis=0))[0])
    plt.subplot(3, 3, i + 1)
    plt.imshow(img)
    plt.axis('off')
    plt.title(f"True: {class_names[label]}\nPred: {class_names[pred]}")
plt.tight_layout()
plt.savefig(f"{SAVE_DIR}/sample_predictions.png")
plt.show(block=False)
plt.pause(3)
plt.close()
