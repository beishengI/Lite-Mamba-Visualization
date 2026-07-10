
import os
os.chdir(r'D:\Lite_Mamba')
# Find the directory with Chinese name
for d in os.listdir('.'):
    if d.startswith(chr(0x53EF)):  # 可
        target_dir = d
        break
readme_path = os.path.join(target_dir, 'README.md')
print(f'Writing to: {readme_path}')
