# Kiểm chứng thuật toán phân bổ thời gian minimax jerk cho robot 2R

Phép thử dùng quỹ đạo ngôi sao năm đoạn, nội suy bậc 7, vận tốc tối đa 1,5 rad/s, gia tốc tối đa 4 rad/s² và giới hạn mô-men 0,65 và 0,35 N·m. Giới hạn mô-men xét hai mô hình động lực học và biên nhiễu như trong dự án.

## Tệp kết quả

- `So_sanh_thuat_toan_jerk_2R.csv` chứa 30 kết quả từ ba thuật toán và mười mốc tổng thời gian. Thời gian tính bằng micro giây. Mỗi thuật toán được đo theo chín lô, mỗi lô lặp 5.000 lần cho tập hoạt động, 1.500 lần cho chia đôi và 120 lần cho SLSQP. Số đo gồm bước phân bổ sau khi đã có trọng số và cận thời lượng. Phép đo dùng một lõi của máy Intel Xeon Platinum 8573C.
- `Kiem_chung_nghiem_jerk_2R.json` chứa cận dưới, cận trên, lịch đã làm tròn đến micro giây và kết quả lấy mẫu trên 2.001 điểm mỗi đoạn. Các giá trị mô-men lấy mẫu là giá trị lớn nhất trong hai mô hình sau khi cộng biên nhiễu. Cận khả thi của lịch được kiểm tra riêng bằng số học khoảng.
- `refined.json` ghi cận đã siết cho từng đoạn. Việc siết cận dùng dung sai 0,002 cho hệ số jerk chuẩn hóa và 0,0001 s cho cận thời lượng. Phép chạy lấy cận mới mất 78,1 s trong môi trường thử nghiệm.
- `So_sanh_thuat_toan_jerk_2R.png` trình bày số đo thời gian và khoảng chứa giá trị tối ưu ở 14,2 s.

## Tái lập

Dùng Python 3.12 với NumPy 2.3.5, SciPy 1.17.0, mpmath 1.3.0 và Matplotlib 3.10.8. Từ thư mục gốc của repo, chạy:

```bash
python -m pip install -r requirements.txt
python appendix/jerk_benchmark/benchmark_minimax.py . --refined appendix/jerk_benchmark/refined.json
python appendix/jerk_benchmark/plot_benchmark.py
```

Dùng `--refine` thay cho `--refined refined.json` để tính lại các cận chặt hơn. Chia đôi dùng 55 bước trên tham số tỷ lệ. SciPy SLSQP dùng Jacobian giải tích và `ftol=1e-12`. Kết quả thời gian phụ thuộc máy và bản thư viện.

Tài liệu đọc thêm về [phân bổ tài nguyên liên tục](https://doi.org/10.1016/j.ejor.2006.12.006), [phép chia đôi trong tối ưu lồi](https://web.stanford.edu/~boyd/cvxbook/) và [SciPy SLSQP](https://docs.scipy.org/doc/scipy/reference/optimize.minimize-slsqp.html).
