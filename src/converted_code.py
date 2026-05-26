import numpy as np
import matplotlib.pyplot as plt
import pandas as pd
import os

def run_analysis(input_file, f_low=100, f_high=4000, debug=False, input_unit="dBV"):
    """
    核心分析函式：計算 A-weighted Noise Floor
    :param input_unit: "dBV" (功率譜) 或 "dBV/sqrt(Hz)" (功率譜密度)
    """
    if not os.path.exists(input_file):
        return f"錯誤: 找不到輸入檔案 '{input_file}'", None

    try:
        # --- 根據副檔名選擇讀取方式 ---
        ext = os.path.splitext(input_file)[-1].lower()
        if ext == '.xlsx':
            df = pd.read_excel(input_file, header=None)
        elif ext == '.txt':
            df = pd.read_csv(input_file, sep=r'\s+', header=None, comment='%')
        else:
            return f"錯誤: 不支援的檔案格式 {ext}", None
        
        # 轉換數值並清除 NaN
        f = pd.to_numeric(df.iloc[:, 0], errors='coerce').values
        asd_dBV = pd.to_numeric(df.iloc[:, 1], errors='coerce').values
        valid_indices = ~np.isnan(f) & ~np.isnan(asd_dBV)
        f = f[valid_indices]
        asd_dBV = asd_dBV[valid_indices]
        
        if len(f) == 0:
            return "錯誤: 檔案內無有效數值數據", None
        
        # 單位轉換: dBV → V (或 V/sqrt(Hz))
        # 數學公式：V = 10^(dBV/20)
        asd_V = 10**(asd_dBV / 20)

        # 計算 A-weighting 權重函式 A(f)
        c1 = 12194.217**2
        c2 = 20.598997**2
        c3 = 107.65265**2
        c4 = 737.86223**2
        
        fsq = f**2
        num = c1*(fsq**2)
        den = (fsq+c2) * np.sqrt((fsq+c3)*(fsq+c4)) * (fsq+c1)
        A = 1.2589 * num / den

        # 計算加權後的結果
        asd_A_V = asd_V * A
        asd_A_dBV = 20 * np.log10(asd_A_V)

        # --- 除錯繪圖部分 ---
        if debug:
            display_unit = "dBV/$\sqrt{Hz}$" if "/" in input_unit else "dBV"
            plt.figure(figsize=(10, 10))
            plt.subplot(3, 1, 1)
            plt.semilogx(f, asd_dBV)
            plt.title(f'Original Data ({display_unit})')
            plt.grid(True, which="both", ls="--")
            plt.subplot(3, 1, 2)
            plt.loglog(f, A)
            plt.title('A-Weighting Filter')
            plt.grid(True, which="both", ls="--")
            plt.subplot(3, 1, 3)
            plt.semilogx(f, asd_A_dBV)
            plt.title(f'A-Weighted Result ({display_unit})')
            plt.tight_layout()
            plt.show()

        # 計算功率 (V^2 或 V^2/Hz)
        psd_A = asd_A_V**2
        mask = (f >= f_low) & (f <= f_high)
        f_band = f[mask]
        psd_A_band = psd_A[mask]

        # --- 核心邏輯修正：根據單位決定計算方式 ---
        # 如果單位是 dBV/sqrt(Hz)，執行數值積分： P = ∫ PSD(f) df
        if any(x in input_unit for x in ["sqrt", "根號", "√"]):
            noise_power_band = np.trapezoid(psd_A_band, f_band)
        else:
            # 如果單位是 dBV，執行能量加總： P = Σ V^2
            noise_power_band = np.sum(psd_A_band)

        noise_rms_band = np.sqrt(noise_power_band)
        noise_rms_band_dBV = 20 * np.log10(noise_rms_band)

        return f"{noise_rms_band_dBV:.4f} dBA", noise_rms_band_dBV

    except Exception as e:
        return f"錯誤: {str(e)}", None