# MaoFan 本地 Fork 改动说明

上游基线：`huladabang/luci-theme-maofan` v1.3.4（原基线为 v1.3.2 `b462e42bf99ee4f79a8592eab0c0f06af734decb`，已合并 v1.3.3/v1.3.4 的 `collector.uc`、`snapshot.uc`、`wan.uc`、`wifi.uc`、`pon.uc`、`cascade.css`、`theme.js` 更新）。

本工作副本版本号提升为 `1.3.7`，包含以下改动。

## 1. 首次进入改为 Dashboard

- 文件：`packages/luci-app-maofan/root/usr/share/luci/menu.d/zzz-luci-app-maofan.json`
- 将 `admin/dashboard` 的 `order` 从 `1` 改为 `0`。
- LuCI 根路径 `/cgi-bin/luci/` 使用 `firstchild` 选择第一个可用菜单；`order=0` 让 Dashboard 在 `quickstart`（通常为 `order=1`）之前胜出。
- 登录后仍会回到当前请求路径；直接访问 `/cgi-bin/luci/` 或登录页时，首次进入会落到 `/cgi-bin/luci/admin/dashboard`。

## 2. 侧边栏功能开关

- 设置弹窗新增「侧边栏功能」区域，只提供两个开关：
  - 关闭首页功能：隐藏 `/cgi-bin/luci/admin/quickstart/`
  - 关闭网络向导：隐藏 `/cgi-bin/luci/admin/network_guide/pages/network`
- 勾选后保存，对应菜单立即从侧边栏隐藏；取消勾选并保存即可恢复。
- 隐藏列表持久化到 UCI：`/etc/config/maofan` 的 `main.sidebar_hidden`，使用逗号分隔的菜单路径，例如：
  ```uci
  option sidebar_hidden 'admin/quickstart,admin/network_guide/pages/network'
  ```
- 隐藏状态会写入浏览器 `localStorage` 作为即时回退；下一次页面加载时优先使用服务端注入的 `window.MAOFAN_SIDEBAR_HIDDEN`，服务端为空时回退到 `localStorage`。
- 主题会在登录后的前 6 秒重复应用隐藏状态，避免 iStoreOS 重新渲染菜单后开关失效。
- 备份导出/恢复、`/etc/config/maofan` 默认配置、rpcd 参数声明均已同步支持 `sidebar_hidden`。

## 3. 涉及文件

- `packages/luci-app-maofan/root/usr/share/luci/menu.d/zzz-luci-app-maofan.json`
- `packages/luci-theme-maofan/ucode/template/themes/maofan/header.ut`
- `packages/luci-theme-maofan/ucode/template/themes/maofan/footer.ut`
- `packages/luci-theme-maofan/ucode/template/themes/maofan/sysauth.ut`
- `packages/luci-theme-maofan/htdocs/luci-static/maofan/theme.js`
- `packages/luci-theme-maofan/htdocs/luci-static/maofan/cascade.css`
- `packages/luci-theme-maofan/htdocs/luci-static/resources/menu-maofan.js`
- `packages/luci-app-maofan/htdocs/luci-static/resources/maofan/dashboard.js`
- `packages/luci-app-maofan/htdocs/luci-static/resources/maofan/dashboard.css`
- `packages/luci-app-maofan/htdocs/luci-static/resources/view/maofan/overview.js`
- `packages/maofan-data/root/etc/config/maofan`
- `packages/maofan-data/root/usr/libexec/rpcd/maofan`
- `packages/maofan-data/root/usr/share/maofan/settings_save.uc`
- `packages/maofan-data/root/usr/share/maofan/config_backup.uc`
- `packages/maofan-data/root/usr/share/maofan/snapshot.uc`
- `scripts/build-ipk.py`
- `tests/check_packages.py`
- `tests/sidebar.test.mjs`

## 4. 本地验证

```sh
python3 scripts/check-js.py
node tests/core.test.mjs
node tests/sidebar.test.mjs
python3 scripts/build-ipk.py
python3 tests/check_packages.py
```

构建产物位于 `dist/`：

- `maofan-data_1.3.6-r1_all.ipk`
- `luci-app-maofan_1.3.6-r1_all.ipk`
- `luci-theme-maofan_1.3.6-r1_all.ipk`

## 5. 安装到路由器

```sh
opkg install /tmp/maofan-data_1.3.6-r1_all.ipk \
  /tmp/luci-app-maofan_1.3.6-r1_all.ipk \
  /tmp/luci-theme-maofan_1.3.6-r1_all.ipk
uci set luci.main.mediaurlbase='/luci-static/maofan'
uci commit luci
rm -f /tmp/luci-indexcache.*
/etc/init.d/rpcd reload
```

然后重新登录，打开「主页」右上角设置按钮，在「侧边栏菜单」中勾选/取消勾选即可。

## 6. iStoreOS 全合一桌装包

新增 `packages/maofan-istoreos/`，把主题、仪表盘、采集器、rpcd 接口和多架构 STUN 二进制合并成一个包：

- `maofan-istoreos_1.3.6-r1_all.ipk`：iStoreOS 24.10 / OpenWrt 24.10 及更早（opkg）
- `maofan-istoreos-auto_1.3.6-r1.run`：自动检测 `opkg` / `apk`，适合 iStoreOS 24.10 与 25.12+
- `.github/workflows/build-istoreos-apk.yml`：用 OpenWrt 25.12.7 SDK 构建原生 `.apk`

STUN 二进制覆盖 `amd64 / 386 / arm64 / armv7 / mips / mipsel / riscv64`，由 `/usr/libexec/maofan-stun` 包装器按 `uname -m` 自动选择。

本地构建：

```sh
python3 scripts/build-istoreos-ipk.py
```

产物位于 `dist/`：

- `maofan-istoreos_1.3.6-r1_all.ipk`
- `maofan-istoreos-auto_1.3.6-r1.run`
- `SHA256SUMS-istoreos.txt`

## 7. ucode 正则修复（1.3.6）

ucode 的正则引擎不支持 `\s`，会把 `\s` 当成字面量 `s`。这会导致：

```text
admin/quickstart  ->  admin/quick + tart
admin/network_guide/pages/network  ->  admin/network_guide/page + /network
```

`snapshot.uc` 返回的 `sidebar_hidden` 因此是乱掉的，侧边栏隐藏匹配不上，设置弹窗也读不到勾选状态。

已把所有 ucode 的 `/[,\s]+/` 改为 POSIX 写法 `/[,[:space:]]+/`，涉及：

- `packages/maofan-data/root/usr/share/maofan/snapshot.uc`
- `packages/maofan-data/root/usr/share/maofan/settings_save.uc`
- `packages/maofan-data/root/usr/share/maofan/config_backup.uc`
- `packages/luci-theme-maofan/ucode/template/themes/maofan/header.ut`

同时在 iStoreOS 25.12.6 实机验证：

- `ubus call maofan snapshot` 正确返回 `["admin/quickstart","admin/network_guide/pages/network"]`
- 首页、网络向导菜单被隐藏，状态菜单不受影响
- 设置弹窗重新打开后两个勾选保持
- `.run` 安装脚本正常退出（补了 `exit 0`）

## 8. 首页服务卡片与首页编辑（1.3.6）

新增「服务状态」卡片行，包含三块：

1. **MosDNS 统计**
   - 查询总数、实时 QPS、平均处理、拦截总数、缓存命中、平均延迟、单次查询
   - 数据来源：`http://127.0.0.1:9091/plugins/stats_collector/api/v1/stats`
2. **OpenClash 统计**
   - 上传/下载速度、上传/下载总量、连接数
   - 数据来源：Clash API `http://127.0.0.1:9090/connections` 与 `/traffic`
3. **连通性测试**
   - 百度搜索、网易云音乐、GitHub、YouTube 延迟
   - 数据来源：Clash API `/proxies/PROXY/delay`

新增后端 RPC：

- `maofan.services` → `packages/maofan-data/root/usr/share/maofan/services.uc`
- 已加入 `rpcd/maofan` 的 `list` 与 `call`，并加入 ACL 读权限

首页编辑：

- 设置弹窗新增「首页服务卡片」区域，可勾选显示/隐藏：
  - MosDNS 统计
  - OpenClash 统计
  - 连通性测试
- 勾选后立即生效，保存后持久化到浏览器 `localStorage`
- 顶部新增「编辑首页」按钮，直接打开设置弹窗

测试：

- iStoreOS 25.12.6 x86_64，MosDNS 5.3.4 + OpenClash 0.48.002
- `ubus call maofan services` 正确返回 MosDNS 与 OpenClash 数据
- 渲染逻辑测试：`336 B/s`、`6.0 KB/s`、`12.8 MB`、`91.7 MB`、`97 ms` 等均正确
