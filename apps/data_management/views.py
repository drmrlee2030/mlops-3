import json
from flask import Blueprint, render_template, redirect, url_for, flash, request, abort
from sqlalchemy.exc import IntegrityError
from datetime import datetime
from apps import data_management
from apps.extensions import db
from apps.dbmodels import Dataset, PreprocessingInfo, UserType, MatchStatus # Enum은 더미로 가져옴
from .forms import DatasetForm, PreprocessingInfoForm
from . import data_management  # __init__.py에서 정의된 객체 import

@data_management.route('/', methods=['GET'])
def data_index():
    """데이터셋 목록 및 버전 관리 메인 페이지"""
    # is_deleted가 False인 데이터셋만 표시
    datasets = Dataset.query.filter_by(is_deleted=False).order_by(Dataset.created_at.desc()).all()
    return render_template('data_management/data_index.html', datasets=datasets)

# --- 데이터셋 (Dataset) 관련 기능 ---

@data_management.route('/create', methods=['GET', 'POST'])
def data_create():
    """데이터셋 등록 및 저장"""
    form = DatasetForm()
    if form.validate_on_submit():
        try:
            # 1. JSON 유효성 검사 (JSON 필드가 있는 경우)
            data_json = None
            if form.data_json.data:
                try:
                    data_json = json.loads(form.data_json.data)
                except json.JSONDecodeError:
                    flash('샘플 데이터는 유효한 JSON 형식이어야 합니다.', 'danger')
                    return render_template('data_management/data_create.html', form=form)

            # 2. Dataset 객체 생성
            new_dataset = Dataset(
                filename=form.filename.data,
                storage_url=form.storage_url.data if form.storage_url.data else None,
                data=data_json,
                is_deleted=False, # 명시적 초기화
                is_archived=False # 명시적 초기화
            )
            
            db.session.add(new_dataset)
            db.session.commit()
            flash(f'데이터셋 "{new_dataset.filename}"이 성공적으로 등록되었습니다.', 'success')
            return redirect(url_for('data_management.data_index'))
        
        except IntegrityError:
            db.session.rollback()
            flash('데이터베이스 오류가 발생했습니다. (중복 파일명 등)', 'danger')
        except Exception as e:
            db.session.rollback()
            flash(f'데이터셋 등록 중 오류 발생: {str(e)}', 'danger')

    return render_template('data_management/data_create.html', form=form)

@data_management.route('/<int:dataset_id>/delete', methods=['POST'])
def data_delete(dataset_id):
    """데이터셋 폐기 (Soft Delete)"""
    dataset = Dataset.query.get_or_404(dataset_id)
    dataset.soft_delete() # dbmodels의 soft_delete 메서드 사용
    db.session.commit()
    flash(f'데이터셋 "{dataset.filename}"이 소프트 삭제 처리되었습니다. (폐기 정책 반영)', 'warning')
    return redirect(url_for('.data_index'))

@data_management.route('/<int:dataset_id>/archive', methods=['POST'])
def data_archive(dataset_id):
    """데이터셋 보존 (Archive)"""
    dataset = Dataset.query.get_or_404(dataset_id)
    dataset.archive() # dbmodels의 archive 메서드 사용
    db.session.commit()
    flash(f'데이터셋 "{dataset.filename}"이 보존(아카이빙) 처리되었습니다.', 'info')
    return redirect(url_for('.data_index'))

# --- 전처리 이력 (PreprocessingInfo) 관련 기능 ---

@data_management.route('/<int:dataset_id>/preprocess', methods=['GET', 'POST'])
def preprocess_create(dataset_id):
    """특정 데이터셋에 대한 전처리 이력 기록/생성"""
    dataset = Dataset.query.get_or_404(dataset_id)
    form = PreprocessingInfoForm()

    if form.validate_on_submit():
        try:
            # 1. JSON 유효성 검사
            steps_json = json.loads(form.preprocessing_steps.data)
            processed_data_json = None
            if form.processed_data_json.data:
                 processed_data_json = json.loads(form.processed_data_json.data)

            # 2. PreprocessingInfo 객체 생성 및 이력 기록
            new_info = PreprocessingInfo(
                dataset_id=dataset.id,
                preprocessing_steps=steps_json,
                processed_data=processed_data_json,
                is_deleted=False # 명시적 초기화
            )
            
            db.session.add(new_info)
            db.session.commit()
            flash(f'데이터셋 "{dataset.filename}"에 대한 전처리 이력이 성공적으로 기록되었습니다.', 'success')
            return redirect(url_for('.preprocess_view', dataset_id=dataset.id))
        
        except json.JSONDecodeError:
            flash('전처리 단계 또는 결과 데이터는 유효한 JSON 형식이어야 합니다.', 'danger')
        except Exception as e:
            db.session.rollback()
            flash(f'전처리 이력 기록 중 오류 발생: {str(e)}', 'danger')

    return render_template('data_management/preprocessing_create.html', form=form, dataset=dataset)

@data_management.route('/<int:dataset_id>/history', methods=['GET'])
def preprocess_view(dataset_id):
    """특정 데이터셋의 전처리 이력 목록 (버전 및 재생성 지원)"""
    dataset = Dataset.query.get_or_404(dataset_id)
    
    # 데이터셋에 연결된 전처리 이력 (PreprocessingInfo) 목록을 시간 역순으로 조회
    # (데이터셋 - 전처리 N:1 관계의 'N'쪽 이력 관리)
    preprocessing_history = PreprocessingInfo.query.filter_by(
        dataset_id=dataset_id, 
        is_deleted=False
    ).order_by(PreprocessingInfo.created_at.desc()).all()
    
    # TrainingRun 모델은 현재 전처리 이력에서 직접 사용하지 않으나, 
    # 데이터셋/전처리 이력을 인수로 받는 TrainingRun 생성 페이지로의 링크를 제공하여 재생성 지원
    
    return render_template(
        'data_management/preprocessing_view.html', 
        dataset=dataset, 
        history=preprocessing_history
    )
