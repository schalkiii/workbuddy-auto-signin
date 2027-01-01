"""逐包积分余额与到期汇总（移植自 ai-ide-daily-checkin 口径）纯函数与接口单测。"""

import unittest
from unittest.mock import patch

import signin


NOW = 1798761600.0  # 固定基准时间


class SummarizeCreditExpiryTests(unittest.TestCase):
    def test_slice_package_uses_slice_remain_and_never_expires(self):
        accounts = [{
            "Status": 0, "PackageCode": "TCACA_code_008_x", "CapacityType": 4,
            "CapacityRemain": 500, "CycleCapacityRemain": 0,
            "SlicePeriodUsageDetails": [{"SlicePeriodCapacityRemainPrecise": "200"}],
            "DeductionEndTime": 1799000000000,
        }]
        summary = signin.summarize_credit_expiry(accounts, now=NOW)
        self.assertEqual(summary["remaining"], 200)
        self.assertNotIn("nearest_expire", summary)

    def test_nearest_expire_prefers_deduction_end_and_free_pack_cycle_end(self):
        near_ms = 1799000000000   # 未来某时刻（epoch 毫秒）
        far_sec = 1799900000      # epoch 秒
        accounts = [
            {"Status": 0, "PackageCode": "PKG_BONUS_1", "CycleCapacityRemainPrecise": "83.4",
             "DeductionEndTime": near_ms},
            {"Status": 0, "PackageCode": "TCACA_code_001_free", "CycleCapacityRemain": 50,
             "CycleEndTime": far_sec},
            # 套餐循环包不参与到期，但计入余额
            {"Status": 0, "PackageCode": "TCACA_code_002_pro", "CycleCapacityRemain": 300,
             "DeductionEndTime": 1700000000000},
            # 非活跃包与已耗尽包均忽略
            {"Status": 3, "PackageCode": "PKG_BONUS_2", "CycleCapacityRemain": 999},
            {"Status": 0, "PackageCode": "PKG_BONUS_3", "CycleCapacityRemain": 0},
        ]
        summary = signin.summarize_credit_expiry(accounts, now=NOW)
        self.assertEqual(summary["remaining"], 433.4)
        self.assertEqual(summary["nearest_credits"], 83.4)
        self.assertEqual(
            summary["nearest_expire"],
            signin.datetime.fromtimestamp(near_ms / 1000).strftime("%m-%d %H:%M"))
        self.assertIn("83.4", signin.format_credit_expiry(summary))

    def test_fetch_credit_expiry_sends_codebuddy_ua_and_parses_response(self):
        doc = {"code": 0, "data": {"Response": {"Data": {"Accounts": [
            {"Status": 0, "PackageCode": "PKG_BONUS_1", "CycleCapacityRemain": 100,
             "DeductionEndTime": "2099-12-31 23:59:59"},
        ]}}}}
        with patch.object(signin, "post", return_value=(200, doc)) as post:
            summary = signin.fetch_credit_expiry({"Authorization": "Bearer t"}, "https://example.com")
        self.assertEqual(summary["remaining"], 100)
        self.assertEqual(post.call_args.args[1]["User-Agent"], "CodeBuddyCN")
        self.assertTrue(post.call_args.args[0].endswith("/billing/meter/get-user-resource"))

    def test_fetch_credit_expiry_failure_returns_none(self):
        with patch.object(signin, "post", return_value=(403, {"code": 10085})):
            self.assertIsNone(signin.fetch_credit_expiry({}, "https://example.com"))

    def test_run_daily_appends_expiry_note_to_report(self):
        with patch.object(signin, "run_auto", return_value=(0, {"result": "CLAIMED", "credit": 100, "report": "已领"})), \
                patch.object(signin, "run_growth", return_value=(0, {"result": "GROWTH", "report": "成长", "idle": True})), \
                patch.object(signin, "fetch_credit_expiry", return_value={
                    "remaining": 500, "expiring_7d": 100, "nearest_expire": "01-05 10:00", "nearest_credits": 100}):
            code, out, _ = signin.run_daily({}, "https://example.com")
        self.assertEqual(code, 0)
        self.assertIn("已领", out["report"])
        self.assertIn("最近到期 01-05 10:00（100）", out["report"])


if __name__ == "__main__":
    unittest.main()
