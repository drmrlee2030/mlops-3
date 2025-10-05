# apps/data_management/forms.py

from flask_wtf import FlaskForm
from wtforms import StringField, TextAreaField, SubmitField, BooleanField, SelectField
from wtforms.validators import DataRequired, Optional

class DatasetForm(FlaskForm):
    """데이터셋 등록 폼"""
    filename = StringField('데이터셋 파일명', validators=[DataRequired()], description='데이터셋의 식별 가능한 이름 (예: transactions_2023.csv)')
    storage_url = StringField('외부 스토리지 URL', validators=[Optional()], description='S3, GCS 등의 외부 저장 경로 (선택 사항)')
    data_json = TextAreaField('샘플 데이터 (JSON)', validators=[Optional()], description='원본 데이터의 일부 또는 전체 (JSON 형식)')
    submit = SubmitField('데이터셋 등록')

class PreprocessingInfoForm(FlaskForm):
    """전처리 이력 등록/실행 폼"""
    # dataset_id는 뷰에서 HiddenField로 처리
    preprocessing_steps = TextAreaField('전처리 단계 (JSON)', validators=[DataRequired()], description='적용한 전처리 방법 명세 (JSON 형식의 리스트 등)')
    processed_data_json = TextAreaField('전처리 결과 샘플 데이터 (JSON)', validators=[Optional()], description='전처리된 데이터의 일부 또는 전체 (JSON 형식)')
    submit = SubmitField('전처리 이력 기록')
