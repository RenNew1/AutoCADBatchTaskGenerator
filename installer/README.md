# Windows 安装包构建说明

## 一键构建

在仓库根目录（PowerShell）：

```powershell
.\installer\build_installer.ps1
```

需要本机已安装 **Python 3.9+** 和 **PyInstaller**（脚本会自动安装 PyInstaller）。

## 产物

| 文件 | 说明 |
|------|------|
| `dist\AutoCADBatchTaskGenerator\` | 绿色版目录：`AutoCADBatchGUI.exe`（界面）、`AutoCADBatchCLI.exe`（命令行） |
| `release\AutoCADBatchTaskGenerator-0.1.0-win64.zip` | 压缩包，解压即用 |
| `release\AutoCADBatchTaskGenerator-0.1.0-Setup.exe` | 若已安装 [Inno Setup 6](https://jrsoftware.org/isinfo.php)，向导式安装包 |

## 终端用户安装方式

### 方式 A：解压 zip

1. 解压到任意目录（不要只复制单个 exe）。
2. 双击 `AutoCADBatchGUI.exe`，或运行 `AutoCADBatchCLI.exe doctor` 做环境检测。
3. 可选：右键以 PowerShell 运行 `Install-Portable.ps1`，会安装到  
   `%LOCALAPPDATA%\Programs\AutoCADBatchTaskGenerator` 并创建桌面快捷方式。

### 方式 B：Setup.exe（需构建机安装 Inno Setup）

按向导安装到「Program Files」，从开始菜单启动。

## 注意

- 安装包**不包含** AutoCAD；本机仍需 **AutoCAD 2014+** 且带 `accoreconsole.exe`。
- 批处理产生的 `input` / `output` / `backup` / `log` 在 **exe 所在目录**（与 `_internal` 同级），便于备份与升级。
- 修改 `build_installer.ps1` 顶部 `$Version` 与 `AutoCADBatchTaskGenerator.iss` 中的版本号以发布新版本。