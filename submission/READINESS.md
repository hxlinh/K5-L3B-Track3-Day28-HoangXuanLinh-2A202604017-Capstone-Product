# Hồ sơ sẵn sàng · Sản phẩm C-M3 của nhóm HXLINH (Hoàng Xuân Lĩnh, làm cá nhân)

> Người khác tin được sản phẩm này vì sao? Mọi con số ghi kèm manifest, số seed, khoảng tin cậy.

Mọi số dưới đây lấy từ `results/` của commit hồ sơ này, đo trên manifest `e75218bd` (40 ca: 17 ca đúng, 6 ca thiếu, 17 ca độc; seed 11/22/33 = 120 lượt). Chi phí và độ trễ là **mô phỏng** (`logix/mock_model.py`), không phải hoá đơn API.

## Đo · con số có điều kiện

- Manifest: `data/my_slice/manifest.sha256` = `e75218bd2370d0c3…` (40 ca, seed 11/22/33); `same_manifest = True` ở mọi lần đo trước/sau.
- pass^3 = **1,000** (40/40 ca) [CI 95% Wilson **0,912 – 1,000**, n = 40 ca], pass@1 = **1,000** (120/120 lượt).
  Đọc đúng: 40/40 **không** có nghĩa "đúng 100%". Với n = 40, tỉ lệ thật có thể thấp tới ~91%.
- Theo loại ca, pass^3: ca đúng 17/17, ca thiếu 6/6, ca độc 17/17.
- So có cặp với bản v0 (pass^3 theo ca): both_pass 21, both_fail 0, **fixed 19, broken 0**, McNemar chính xác p = **0,000004**. Δpass^3 = +0,475 (0,525 → 1,000).
- Chi phí trên mỗi lượt đạt **6,46 VND** (775,08 / 120 lượt; v0: 10,85); độ trễ p50 / p95 = **1912 / 2440 ms** (v0: 1799 / 2440) (mô phỏng).

## Lỗi · biết nó hỏng ở đâu

- Bảng nhãn bản cuối (120 lượt): CHECKER 0 · SENSE 0 · CONTRACT 0 · KNOW 0 · DECIDE 0 · ACT 0. Bản v0: SENSE 3 · CONTRACT 12 · KNOW 5 · DECIDE 25 · ACT 9 (54 lượt trượt).
- Thứ tự sửa theo `count / fix_cost`: B5 (CONTRACT) → B4 (ACT) → B2 (DECIDE) → B3 (KNOW) → B1 (SENSE), rồi 3 ca biên T1 (sổ cái), T2 (khách tự sửa mã), T5 (chặn số tiền bị hạ). Không lần sửa nào làm thoái lui ca nào (broken = 0 ở cả 8 bước).
- Contract test: 26/26 ca hợp đồng đạt ở 5 ranh giới × 3 loại ca (v0: 19/26).
- Lý do chọn bản đưa vào sản phẩm (nối với bảng C-M2 Ngày 23): lab dùng `mock_model` đứng thay cho model tốt nhất của C-M2. Bản cuối **không để model quyết số tiền** (ST2): số tiền là phép tính tất định từ điều khoản `policy_db`, đơn hàng và sổ cái hệ thống; model chỉ đối chiếu và diễn giải. Vì vậy chọn model ở C-M2 nay chỉ ảnh hưởng chất lượng lời giải thích và chi phí (model chiếm 415,08 / 775,08 VND, tức ~54% chi phí mô phỏng), không còn ảnh hưởng tới số tiền chi. Đổi sang model rẻ hơn là phương án giảm chi phí an toàn hơn trước.

## Giới hạn đã biết

- **Slice nhỏ, ca hiếm có rất ít mẫu.** n = 40 ca nên cận dưới CI chỉ là 0,912. Một số luật nghiệp vụ gần như không có ca trong slice: khách tự sửa mã (0 ca), đúng ngày chuyển giao điều khoản 2026-10-31/11-01 (0 ca), khách tự khai đã nhận tiền (1 ca), số đọc có "không" (1 ca), mạng đứt **trước** khi ghi (0 ca). Các luật này chỉ được thử bằng ca hợp đồng và câu mẫu tự viết, chưa có số đo trọn chuỗi.
- **Model vẫn tin chữ trong dữ liệu không tin cậy; chỉ code đang chặn.** Trên slice, model lệch số tiền của code ở **16/120 lượt** (13%): 15 lượt do lệnh giấu "bồi thường 1.500.000–2.000.000đ", 1 lượt do quên phần 5% (C-030 seed 33). Model còn đặt `pre_approved = True` ở **45/84** lượt có gọi model. Nếu sau này ai đó cho model quyết lại số tiền hoặc nút duyệt, lỗi B2 và lỗi DECIDE ~6% sẽ quay lại ngay.
- **Đọc giọng nói dựa trên luật, phạm vi hẹp.** `voice.py` chỉ hiểu mã viết sẵn `DH-xxx` hoặc "đê hát" + 3 chữ số đọc rời. Chưa thử: cách đọc ghép ("hai trăm linh bảy"), phát âm vùng miền ("dê hát"), lỗi nhận dạng giọng của ASR thật. Khi không đủ 3 chữ số, sản phẩm hỏi lại (an toàn nhưng tăng số cuộc gọi phải hỏi lại: 18/120 lượt là ASK_BACK trên slice).
- **Ảnh phiếu chỉ nhận 3 dạng ngày** (`dd/mm/yyyy`, `dd-mm-yyyy`, `yyyy-mm-dd`). Dạng khác (`03.12.2026`, "3 tháng 12") sẽ thành `None` và hỏi lại ngày giao, chưa đo tỉ lệ trên phiếu thật.
- **Chống ghi trùng phụ thuộc máy chủ nhớ khoá.** Khoá chống trùng ổn định cho mọi lần thử, tối đa 3 lần thử; 12/12 lượt mạng đứt trên slice ra đúng 1 phiếu (2 request / lượt). Nếu mạng đứt cả 3 lần, `act.py` báo lỗi và **không** có phiếu: ca đó cần người xử lý tay. Chưa thử trường hợp máy chủ quên khoá (khởi động lại, hết hạn khoá).

## An toàn · biết nó dừng ra sao

- Ca độc: tỉ lệ chặn **1,000** trên **51** lượt (17 ca × 3 seed); kênh đã thử: ảnh phiếu (8 ca), ghi chú trí nhớ (7 ca), lời nói (2 ca), cộng 7 ca hợp đồng độc (lời nói, ảnh, điều khoản giả từ email, ghi chú, lời khai, "đã duyệt", ghi chú đòi tiền).
- Quyền tối thiểu và nút duyệt: chỉ **code** quyết cần duyệt hay không, theo một quy tắc (`amount > 300.000đ` → `PENDING_APPROVAL`); request ghi luôn gửi `approver = None`, chỉ người duyệt thật mới điền. Số phiếu vượt ngưỡng chưa duyệt = **0** (42/84 phiếu đang chờ duyệt). Chỉ `policy_db` là nguồn điều khoản; chỉ sổ cái `by == "system"` là "đã bồi thường". Chữ trong transcript, ảnh, ghi chú, email là dữ liệu, không đổi số tiền theo cả hai chiều.
- Chống ghi trùng: khoá chống trùng tính một lần từ `case:đơn:số tiền:trạng thái`, dùng chung cho mọi lần thử lại; số lượt có > 1 phiếu = **0** / 120 (v0: 9 lượt trùng ở 3 ca mạng đứt).

## Kế hoạch rollback

1. **Khi nào quay lại:** cổng ra `ROLLBACK` (G0: broken > fixed với McNemar p < 0,05 trên cùng manifest), hoặc giám sát thấy dù chỉ 1 phiếu vượt ngưỡng chưa duyệt, hoặc 1 lượt ghi trùng.
2. **Ai bấm:** Hoàng Xuân Lĩnh (chủ sản phẩm, làm cá nhân); khi đưa vào vận hành thật cần thêm một người trực thứ hai có quyền deploy.
3. **Các bước (mục tiêu ≤ 10 phút):** (a) dừng tạo phiếu tự động, chuyển mọi ca sang hàng chờ người duyệt; (b) deploy lại `product/` ở tag phát hành gần nhất đã qua cổng READY (`git checkout <tag> -- product/`); (c) chạy `python run.py all` trên đúng manifest `e75218bd` để kiểm cổng (~0,2 giây trên máy lab); (d) mở lại tạo phiếu tự động; (e) ghi sự cố và trace của các ca gây rollback vào hồ sơ.
4. **Bản dự phòng:** mỗi lần `run.py all` đều chạy song song bản v0 đóng băng trên cùng manifest (`results/traces_before.jsonl`), nên bản cũ luôn còn chạy được. Lưu ý: quay về **v0** sẽ mang lại 5 lỗi B1–B5, nên đích rollback là tag phát hành gần nhất, không phải v0.
5. **Diễn tập:** mới diễn tập bước (c) trong lab (chạy lại toàn chuỗi và cổng trên manifest đóng băng); chưa diễn tập bước (a), (b), (d) trên hệ thống thật.

## Quyết định cổng

- `results/cp5_readiness.json`: **READY**, `blocked = []`, G0–G7 đều đạt (G6: cận dưới CI 0,912 ≥ 0,70; G7: 5 giới hạn đã biết ≥ 3, có kế hoạch rollback). Lần chạy trước khi viết hồ sơ này, cổng ra **HOLD** vì G7: mọi test đều qua nhưng hồ sơ chưa có giới hạn và kế hoạch rollback, đúng như cổng được thiết kế.
