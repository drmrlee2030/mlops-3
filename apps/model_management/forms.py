# apps/model_management/forms.py
from flask_wtf import FlaskForm
from wtforms import StringField, TextAreaField, SubmitField, SelectField, HiddenField, FloatField, BooleanField, validators # HiddenField와 validators import

from wtforms.validators import DataRequired, Optional
from datetime import datetime

# 임시 사용자 ID (실제로는 Flask-Login에서 가져옴)
DUMMY_USER_ID = 1

class ModelInfoForm(FlaskForm):
    """모델 메타 정보 등록 폼 (ModelInfo)"""
    name = StringField('모델 이름', validators=[DataRequired()], description='모델의 식별 가능한 이름 (예: Transaction_Fraud_Detector)')
    model_type = StringField('모델 타입', validators=[DataRequired()], description='모델의 종류 (예: XGBoostClassifier, ResNet50)')
    project = StringField('프로젝트/도메인', validators=[Optional()], description='모델이 속한 프로젝트 (예: Finance, Healthcare)')
    owner_id = HiddenField('소유자 ID', default=DUMMY_USER_ID)
    submit = SubmitField('모델 정보 등록')

class TrainingRunForm(FlaskForm):
    """학습 실행 및 실험 추적 폼 (TrainingRun)"""
    model_info_id = HiddenField('모델 ID', validators=[DataRequired()])
    dataset_id = SelectField('사용 데이터셋', validators=[DataRequired()], coerce=int, description='학습에 사용된 원본 데이터셋')
    preprocessing_info_id = SelectField('전처리 이력', validators=[Optional()], coerce=int, description='사용된 전처리 버전 (선택 사항)')
    hyperparameters_json = TextAreaField('하이퍼파라미터 (JSON)', validators=[Optional()], default='{"learning_rate": 0.01, "n_estimators": 100}', description='사용된 하이퍼파라미터 설정 (JSON 형식)')
    code_version = StringField('코드 버전', validators=[Optional()], description='학습 코드의 Git Commit Hash 또는 버전')
    submit = SubmitField('학습 실행 시뮬레이션 및 이력 기록')

class ModelVersionForm(FlaskForm):
    """모델 버전 및 아티팩트 관리 폼 (ModelVersion)"""
    training_run_id = HiddenField('Training Run ID', validators=[validators.InputRequired()])
    #training_run_id = HiddenField('학습 실행 ID', validators=[validators.InputRequired()])
    version_number = StringField('버전 번호', validators=[DataRequired()], description='모델의 Semantic Version (예: 1.0.1)')
    artifact_path = StringField('모델 아티팩트 경로', validators=[Optional()], description='S3, Minio 등의 저장 경로')
    metrics_json = TextAreaField('주요 평가지표 (JSON)', validators=[DataRequired()], default='{"accuracy": 0.95, "f1_score": 0.90}', description='테스트셋 성능 평가지표 (JSON 형식)')
    is_deployed = BooleanField('배포 즉시 활성화', default=False, description='이 버전을 프로덕션으로 즉시 배포합니다.')
    deployment_url = StringField('서빙 URL', validators=[Optional()], description='배포된 모델의 추론 API Endpoint')
    
    # MLResult에 기록될 성능 상세 정보
    ml_features_json = TextAreaField('MLResult - Features (JSON)', validators=[Optional()], default='["age", "gender", "income"]', description='학습에 사용된 주요 Feature 목록 (JSON 형식)')
    ml_metrics_json = TextAreaField('MLResult - 상세 Metrics (JSON)', validators=[Optional()], default='{"roc_auc": 0.98, "precision": 0.85, "recall": 0.95}', description='상세 평가지표 기록 (JSON 형식)')

    submit = SubmitField('모델 버전 등록 및 배포')