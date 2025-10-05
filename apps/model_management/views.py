# apps/model_management/views.py
import json
import random
from flask import Blueprint, render_template, redirect, url_for, flash, request, abort
from sqlalchemy.exc import IntegrityError
from datetime import datetime, timedelta

from wtforms import BooleanField

from apps.extensions import db

from apps.dbmodels import ModelInfo, Service, TrainingRun, ModelVersion, MLResult, Dataset, PreprocessingInfo, TrainingStatus, DUMMY_USER_ID

from .forms import ModelInfoForm, TrainingRunForm, ModelVersionForm

# 🚨 현재 블루프린트 객체 (views.py가 __init__.py에 정의된 객체를 가져옴)
from . import model_management 

# 🚨 불필요한 import 제거:
# from apps import model_management  <- (상대 경로 import로 충분)

# ModelVersionForm에 BooleanField가 필요하므로 더미 폼을 재정의합니다.
# 실제 폼은 forms.py에 정의되어 있지만, 여기서 임시로 정의하여 View가 작동하도록 합니다.
# class ModelVersionForm(ModelInfoForm):
#    is_deployed = BooleanField('배포 즉시 활성화', default=False)
#    # 다른 필드는 forms.py에 정의되어 있다고 가정

# --- ModelInfo (모델 생성 및 관리) ---
@model_management.route('/', methods=['GET'])
def model_index():
    models_with_latest_run = []
    models = ModelInfo.query.filter_by(is_deleted=False).all()
    
    for model in models:
        # ✅ 뷰 함수 내에서 최신 TrainingRun을 직접 쿼리
        #    이전 오류를 해결하기 위해 'model_id' 대신 'model_info_id' 사용 가정
        latest_run = TrainingRun.query.filter_by(
            model_info_id=model.id  
        ).order_by(TrainingRun.start_time.desc()).first()
        
        # 모델 객체에 'latest_run'이라는 새로운 속성으로 결과를 추가
        model.latest_run = latest_run
        models_with_latest_run.append(model)
        
    # 템플릿으로 처리된 모델 리스트 전달
    return render_template('model_management/model_index.html', models=models_with_latest_run)

@model_management.route('/create', methods=['GET', 'POST'])
def model_create():
    """모델 메타 정보 등록"""
    form = ModelInfoForm()
    if form.validate_on_submit():
        try:
            new_model = ModelInfo(
                name=form.name.data,
                model_type=form.model_type.data,
                project=form.project.data,
                owner_id=DUMMY_USER_ID, # 임시 설정
            )
            db.session.add(new_model)
            db.session.commit()
            flash(f'모델 정보 "{new_model.name}"이 성공적으로 등록되었습니다.', 'success')
            return redirect(url_for('.model_index'))
        except IntegrityError:
            db.session.rollback()
            flash('모델 이름이 중복됩니다.', 'danger')
        except Exception as e:
            db.session.rollback()
            flash(f'모델 등록 중 오류 발생: {str(e)}', 'danger')

    return render_template('model_management/model_create.html', form=form)

# --- TrainingRun (학습 이력 및 실험 추적) ---

@model_management.route('/<int:model_id>/train', methods=['GET', 'POST'])
def training_create(model_id):
    """새로운 학습 실행 기록 (실험 추적)"""
    model_info = ModelInfo.query.get_or_404(model_id)
    form = TrainingRunForm()

    # 폼 필드 동적 설정: 데이터셋 및 전처리 이력 목록
    datasets = Dataset.query.filter_by(is_deleted=False).all()
    preproc_infos = PreprocessingInfo.query.filter_by(is_deleted=False).all()
    
    dataset_choices = [(d.id, f"{d.id}: {d.filename}") for d in datasets]
    preproc_choices = [(0, '--- 전처리 이력 없음 (Raw Data) ---')] + [(p.id, f"{p.id}: {p.dataset.filename} - {p.created_at.strftime('%Y%m%d%H%M')}") for p in preproc_infos]

    form.dataset_id.choices = dataset_choices
    form.preprocessing_info_id.choices = preproc_choices
    form.model_info_id.data = model_id # Hidden field 값 설정

    if form.validate_on_submit():
        try:
            # 1. JSON 유효성 검사 및 데이터 준비
            hyperparameters = json.loads(form.hyperparameters_json.data)
            
            # 2. TrainingRun 기록 (학습 시뮬레이션)
            start_time = datetime.now()
            end_time = start_time + timedelta(minutes=random.randint(5, 60)) 
            
            new_run = TrainingRun(
                model_info_id=model_id,
                dataset_id=form.dataset_id.data,
                preprocessing_info_id=form.preprocessing_info_id.data if form.preprocessing_info_id.data else None,
                hyperparameters=hyperparameters,
                status=TrainingStatus.COMPLETED,
                start_time=start_time,
                end_time=end_time,
                code_version=form.code_version.data,
            )
            
            db.session.add(new_run)
            db.session.commit()
            flash(f'모델 학습 실행 이력 (Run ID: {new_run.id})이 성공적으로 기록되었습니다.', 'success')
            
            return redirect(url_for('.version_create', run_id=new_run.id))
        
        except json.JSONDecodeError:
            flash('하이퍼파라미터는 유효한 JSON 형식이어야 합니다.', 'danger')
        except Exception as e:
            db.session.rollback()
            flash(f'학습 이력 기록 중 오류 발생: {str(e)}', 'danger')

    return render_template('model_management/training_create.html', form=form, model_info=model_info)

# --- ModelVersion & MLResult (모델 버전 및 아티팩트 관리) ---

@model_management.route('/run/<int:run_id>/version', methods=['GET', 'POST'])
def version_create(run_id):
    """학습 결과로 모델 버전 및 아티팩트 등록"""
    training_run = TrainingRun.query.get_or_404(run_id)

    if training_run.model_version:
        flash(f'Run ID {run_id}은 이미 버전 {training_run.model_version.version_number}로 등록되었습니다.', 'warning')
        return redirect(url_for('.run_detail', run_id=run_id))
        
    form = ModelVersionForm()
    form.training_run_id.data = run_id

    if form.validate_on_submit():
        try:
            # 1. JSON 데이터 준비
            metrics = json.loads(form.metrics_json.data)
            ml_features = json.loads(form.ml_features_json.data)
            ml_metrics = json.loads(form.ml_metrics_json.data)
            
            # 2. ModelVersion 객체 생성 (배포 관련 필드 사용)
            is_deployed = form.is_deployed.data
            deployment_url = form.deployment_url.data if form.deployment_url.data else None

            # 배포 연동을 위해 Service Endpoint에 값이 있는지 확인하고, 있다면 ModelVersion에 기록
            if is_deployed and deployment_url:
                # Service Endpoint가 유효한지 확인 (실제 배포는 외부 시스템에서 진행되지만, DB에는 기록)
                service = db.session.query(Service).filter_by(service_endpoint=deployment_url, is_active=True).first()
                if not service:
                    flash("배포 URL에 해당하는 활성화된 서비스가 없습니다. 서비스 관리에서 먼저 등록해주세요.", 'warning')
                    is_deployed = False
                    deployment_url = None
                
            new_version = ModelVersion(
                model_info_id=training_run.model_info_id,
                training_run_id=run_id,
                version_number=form.version_number.data,
                artifact_path=form.artifact_path.data if form.artifact_path.data else None,
                metrics=metrics,
                is_deployed=is_deployed,
                deployed_at=datetime.now() if is_deployed else None,
                deployment_url=deployment_url,
            )
            db.session.add(new_version)
            
            # 3. MLResult 객체 생성
            new_ml_result = MLResult(
                training_run_id=run_id,
                features=ml_features,
                target=f"{training_run.model_info.name}_target",
                metrics=ml_metrics,
            )
            db.session.add(new_ml_result)

            db.session.commit()
            flash(f'모델 버전 "{new_version.version_number}" 등록 및 결과 이력이 성공적으로 기록되었습니다.', 'success')
            return redirect(url_for('.run_detail', run_id=run_id))
        
        except json.JSONDecodeError:
            flash('평가지표 및 MLResult 관련 필드는 유효한 JSON 형식이어야 합니다.', 'danger')
        except Exception as e:
            db.session.rollback()
            flash(f'모델 버전 등록 중 오류 발생: {str(e)}', 'danger')

    return render_template('model_management/version_create.html', form=form, training_run=training_run)

# --- Audit & Traceability View ---

@model_management.route('/run/<int:run_id>', methods=['GET'])
def run_detail(run_id):
    """학습 실행, 모델 버전, MLResult 상세 정보 추적"""
    training_run = TrainingRun.query.get_or_404(run_id)
    return render_template('model_management/run_detail.html', run=training_run)

# --- Helper Views for Soft Delete/Archive (ModelInfo) ---

@model_management.route('/<int:model_id>/delete', methods=['POST'])
def model_delete(model_id):
    """모델 정보 폐기 (Soft Delete)"""
    model = ModelInfo.query.get_or_404(model_id)
    model.soft_delete()
    db.session.commit()
    flash(f'모델 "{model.name}" 정보가 소프트 삭제 처리되었습니다.', 'warning')
    return redirect(url_for('.model_index'))

@model_management.route('/<int:model_id>/archive', methods=['POST'])
def model_archive(model_id):
    """모델 정보 보존 (Archive)"""
    model = ModelInfo.query.get_or_404(model_id)
    model.archive()
    db.session.commit()
    flash(f'모델 "{model.name}" 정보가 보존(아카이빙) 처리되었습니다.', 'info')
    return redirect(url_for('.model_index'))

