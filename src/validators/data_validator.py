"""数据验证和边界检查模块"""
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime, timedelta
from config.rules_config import get_validation_config


class ValidationError(Exception):
    """验证错误异常"""
    pass


class DataValidator:
    """数据验证器"""

    def __init__(self):
        self.validation_config = get_validation_config()

    def validate_bed_flow_record(self, record: Dict[str, Any]) -> Tuple[bool, Optional[str]]:
        """验证床位流转记录

        Args:
            record: 床位流转记录字典

        Returns:
            Tuple[bool, Optional[str]]: (是否有效, 错误信息)
        """
        required_fields = ['patient_id', 'ward', 'bed_number', 'in_time']

        for field in required_fields:
            if field not in record or record[field] is None:
                return False, f"缺少必填字段: {field}"

        # 验证 patient_id 非空
        if not record['patient_id'] or str(record['patient_id']).strip() == '':
            return False, "patient_id 不能为空"

        # 验证 ward 非空
        if not record['ward'] or str(record['ward']).strip() == '':
            return False, "ward 不能为空"

        # 验证 bed_number 非负
        if 'bed_number' in record:
            try:
                bed_num = int(record['bed_number'])
                if bed_num < 0:
                    return False, "bed_number 不能为负数"
            except (ValueError, TypeError):
                return False, "bed_number 必须是有效的数字"

        # 验证时间格式
        if 'in_time' in record:
            if not self._is_valid_datetime(record['in_time']):
                return False, "in_time 时间格式无效"

        if 'out_time' in record and record['out_time']:
            if not self._is_valid_datetime(record['out_time']):
                return False, "out_time 时间格式无效"
            # out_time 应在 in_time 之后
            if self._is_valid_datetime(record['in_time']):
                try:
                    in_dt = self._parse_datetime(record['in_time'])
                    out_dt = self._parse_datetime(record['out_time'])
                    if out_dt <= in_dt:
                        return False, "out_time 必须在 in_time 之后"
                except Exception:
                    pass

        return True, None

    def validate_antibiotic_record(self, record: Dict[str, Any]) -> Tuple[bool, Optional[str]]:
        """验证抗菌药物医嘱记录

        Args:
            record: 抗菌药物医嘱记录字典

        Returns:
            Tuple[bool, Optional[str]]: (是否有效, 错误信息)
        """
        required_fields = ['patient_id', 'drug_name', 'order_time']

        for field in required_fields:
            if field not in record or record[field] is None:
                return False, f"缺少必填字段: {field}"

        # 验证 patient_id 非空
        if not record['patient_id'] or str(record['patient_id']).strip() == '':
            return False, "patient_id 不能为空"

        # 验证 drug_name 非空
        if not record['drug_name'] or str(record['drug_name']).strip() == '':
            return False, "drug_name 不能为空"

        # 验证 order_time 时间格式
        if 'order_time' in record:
            if not self._is_valid_datetime(record['order_time']):
                return False, "order_time 时间格式无效"

        # 验证剂量合理性（如果提供）
        if 'dosage' in record and record['dosage'] is not None:
            try:
                dosage = float(record['dosage'])
                if dosage < 0:
                    return False, "dosage 不能为负数"
            except (ValueError, TypeError):
                return False, "dosage 必须是有效的数字"

        return True, None

    def validate_microbial_record(self, record: Dict[str, Any]) -> Tuple[bool, Optional[str]]:
        """验证微生物培养记录

        Args:
            record: 微生物培养记录字典

        Returns:
            Tuple[bool, Optional[str]]: (是否有效, 错误信息)
        """
        required_fields = ['patient_id', 'specimen_type', 'culture_date']

        for field in required_fields:
            if field not in record or record[field] is None:
                return False, f"缺少必填字段: {field}"

        # 验证 patient_id 非空
        if not record['patient_id'] or str(record['patient_id']).strip() == '':
            return False, "patient_id 不能为空"

        # 验证 specimen_type 非空
        if not record['specimen_type'] or str(record['specimen_type']).strip() == '':
            return False, "specimen_type 不能为空"

        # 验证 culture_date 时间格式
        if 'culture_date' in record:
            if not self._is_valid_datetime(record['culture_date']):
                return False, "culture_date 时间格式无效"

        # 验证报告日期（如果提供）应在培养日期之后
        if 'report_date' in record and record['report_date']:
            if not self._is_valid_datetime(record['report_date']):
                return False, "report_date 时间格式无效"
            if 'culture_date' in record and self._is_valid_datetime(record['culture_date']):
                try:
                    culture_dt = self._parse_datetime(record['culture_date'])
                    report_dt = self._parse_datetime(record['report_date'])
                    if report_dt < culture_dt:
                        return False, "report_date 不能早于 culture_date"
                except Exception:
                    pass

        return True, None

    def validate_date_range(
        self,
        records: List[Dict[str, Any]],
        max_days: Optional[int] = None
    ) -> Tuple[bool, Optional[str]]:
        """验证记录集合的日期范围

        Args:
            records: 记录列表
            max_days: 最大天数限制（可选）

        Returns:
            Tuple[bool, Optional[str]]: (是否有效, 错误信息)
        """
        if not records:
            return False, "记录列表为空"

        if max_days is None:
            validation_config = self.validation_config
            max_days = validation_config.get('max_date_range_days', 365)

        # 收集所有日期
        dates = []
        for record in records:
            for key in ['in_time', 'out_time', 'order_time', 'culture_date', 'report_date']:
                if key in record and record[key]:
                    if self._is_valid_datetime(record[key]):
                        dates.append(self._parse_datetime(record[key]))

        if len(dates) < 2:
            return True, None  # 不足以检查范围

        min_date = min(dates)
        max_date = max(dates)
        days_diff = (max_date - min_date).days

        if days_diff > max_days:
            return False, f"日期范围 {days_diff} 天超过限制 {max_days} 天"

        return True, None

    def validate_record_count(self, records: List[Any], max_count: Optional[int] = None) -> Tuple[bool, Optional[str]]:
        """验证记录数量是否超限

        Args:
            records: 记录列表
            max_count: 最大记录数（可选）

        Returns:
            Tuple[bool, Optional[str]]: (是否有效, 错误信息)
        """
        if max_count is None:
            validation_config = self.validation_config
            max_count = validation_config.get('max_records_per_file', 100000)

        if len(records) > max_count:
            return False, f"记录数 {len(records)} 超过限制 {max_count}"

        return True, None

    def _is_valid_datetime(self, value: Any) -> bool:
        """检查值是否为有效的日期时间"""
        if value is None:
            return False
        if isinstance(value, datetime):
            return True
        if isinstance(value, str):
            return self._parse_datetime(value) is not None
        return False

    def _parse_datetime(self, value: Any) -> Optional[datetime]:
        """解析日期时间字符串"""
        if isinstance(value, datetime):
            return value

        if isinstance(value, str):
            date_formats = self.validation_config.get('date_formats', [
                "%Y-%m-%d",
                "%Y/%m/%d",
                "%Y-%m-%d %H:%M:%S",
                "%Y/%m/%d %H:%M:%S"
            ])
            for fmt in date_formats:
                try:
                    return datetime.strptime(value, fmt)
                except ValueError:
                    continue
        return None


def validate_bed_flow(record: Dict[str, Any]) -> Tuple[bool, Optional[str]]:
    """便捷验证函数"""
    validator = DataValidator()
    return validator.validate_bed_flow_record(record)


def validate_microbial(record: Dict[str, Any]) -> Tuple[bool, Optional[str]]:
    """便捷验证函数"""
    validator = DataValidator()
    return validator.validate_microbial_record(record)


def validate_date_range(records: List[Dict[str, Any]], max_days: Optional[int] = None) -> Tuple[bool, Optional[str]]:
    """便捷验证函数"""
    validator = DataValidator()
    return validator.validate_date_range(records, max_days)