import pandas as pd
import numpy as np
import pickle
import warnings
from tqdm import tqdm  
import matplotlib.pyplot as plt
import seaborn as sns


from sklearn.model_selection import train_test_split
from sklearn.preprocessing import MinMaxScaler  
from sklearn.metrics import classification_report, confusion_matrix, accuracy_score, recall_score, f1_score
from sklearn.linear_model import LogisticRegression
from sklearn.svm import SVC
from sklearn.ensemble import RandomForestClassifier
from sklearn.tree import DecisionTreeClassifier
from sklearn.neighbors import KNeighborsClassifier


try:
    from xgboost import XGBClassifier
    HAS_XGB = True
except ImportError:
    HAS_XGB = False
    print("⚠️ تنبيه: مكتبة xgboost غير موجودة. سيتم استبعاد نموذج XGBoost. قم بتثبيتها عبر: pip install xgboost")

from imblearn.over_sampling import SMOTE

warnings.filterwarnings('ignore')

# ==========================================
#
# ==========================================
print(" جاري تحميل البيانات...")
df = pd.read_csv('creditcard.csv')

# السطور 38-40
X = df.drop('Class', axis=1)  # جميع الأعمدة ما عدا Class
y = df['Class']                # عمود Class فقط


print(" جاري تطبيع البيانات (Scaling Amount)...")
scaler = MinMaxScaler()
X['Amount'] = scaler.fit_transform(X[['Amount']])

# ==========================================

# ==========================================

X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42, stratify=y)


print(" جاري تطبيق SMOTE لموازنة الفئات...")
smote = SMOTE(random_state=42)
X_train_resampled, y_train_resampled = smote.fit_resample(X_train, y_train)
print(f"✅ تم موازنة البيانات. التوزيع الجديد: {y_train_resampled.value_counts().to_dict()}")

# ==========================================
# 
# ==========================================
models = {
    'Logistic Regression': LogisticRegression(max_iter=1000, random_state=42),
    'SVC (Linear)': SVC(kernel='linear', probability=True, random_state=42),
    'Random Forest': RandomForestClassifier(n_estimators=100, max_depth=10, random_state=42),
    'Decision Tree': DecisionTreeClassifier(max_depth=10, random_state=42),
    'K-Neighbors': KNeighborsClassifier(n_neighbors=5)
}

if HAS_XGB:
    models['XGBoost'] = XGBClassifier(use_label_encoder=False, eval_metric='logloss', random_state=42)

# ==========================================
# 
# ==========================================
results = {}
best_f1 = 0
best_model = None
best_name = ""

print("\n بدء تدريب النماذج ومقارنتها:")
for name, model in tqdm(models.items()):
    
    model.fit(X_train_resampled, y_train_resampled)
    
    
    y_pred = model.predict(X_test)
    
    
    acc = accuracy_score(y_test, y_pred)
    rec = recall_score(y_test, y_pred)  
    f1 = f1_score(y_test, y_pred)       
    
    results[name] = {
        'Accuracy': acc,
        'Recall': rec,
        'F1': f1,
        'Model': model
    }

# ==========================================
# 
# ==========================================
print("\n جدول مقارنة النماذج:")
print(f"{'Model':<25} | {'Accuracy':<10} | {'Recall':<10} | {'F1-Score':<10}")
print("-" * 65)

for name, metrics in results.items():
    print(f"{name:<25} | {metrics['Accuracy']:<10.4f} | {metrics['Recall']:<10.4f} | {metrics['F1']:<10.4f}")
    
    # 
    if metrics['F1'] > best_f1:
        best_f1 = metrics['F1']
        best_model = metrics['Model']
        best_name = name

print("-" * 65)
print(f"\n النموذج الفائز هو: {best_name} (F1-Score: {best_f1:.4f})")

# ==========================================
# 
# ==========================================
# 
model_data = {
    'model': best_model,
    'features': X.columns.tolist(),
    'scaler': scaler  # 
}

with open('model.pkl', 'wb') as f:
    pickle.dump(model_data, f)

print(f" تم حفظ النموذج الفائز ({best_name}) في ملف model.pkl بنجاح.")
print(" ملاحظة: تأكد من تحديث ملف app.py ليعمل مع الـ Scaler المحفوظ!")