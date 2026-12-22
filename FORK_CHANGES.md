# MaoFan 本地 Fork 改动说明

上游基线：`huladabang/luci-theme-maofan` `main`，提交 `b462e42bf99ee4f79a8592eab0c0f06af734decb`（v1.3.2）。

本工作副本版本号提升为 `1.3.3`，包含以下改动。

## 1. 首次进入改为 Dashboard

- 文件：`packages/luci-app-maofan/root/usr/share/luci/menu.d/zzz-luci-app-maofan.json`
- 将 `admin/dashboard` 的 `order` 从 `1` 改为 `0`。
- LuCI 根路径 `/cgi-bin/luci/` 使用 `firstchild` 选择第一个可用菜单；`order=0` 让 Dashboard 在 `quickstart`（通常为 `order=1`）之前胜出。
- 登录后仍会回到当前请求路径；直接访问 `/cgi-bin/luci/` 或登录页时，首次进入会落到 `/cgi-bin/luci/admin/dashboard`。

## 2. 侧边栏菜单显示/隐藏选择

- 设置弹窗新增「侧边栏菜单」区域，列出当前侧边栏的顶级菜单项。
- 取消勾选后保存，对应菜单立即从侧边栏隐藏；「全部显示」可一键恢复。
- 隐藏列表持久化到 UCI：`/etc/config/maofan` 的 `main.sidebar_hidden`，使用逗号分隔的菜单路径，例如：
  ```uci
  option sidebar_hidden 'admin/status,admin/system'
  ```
- 隐藏状态会写入浏览器 `localStorage` 作为即时回退，并在下一次页面加载时由服务端注入的 `window.MAOFAN_SIDEBAR_HIDDEN` 覆盖，保证多浏览器/多设备一致。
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

- `maofan-data_1.3.3-r1_all.ipk`
- `luci-app-maofan_1.3.3-r1_all.ipk`
- `luci-theme-maofan_1.3.3-r1_all.ipk`

## 5. 安装到路由器

```sh
opkg install /tmp/maofan-data_1.3.3-r1_all.ipk \
  /tmp/luci-app-maofan_1.3.3-r1_all.ipk \
  /tmp/luci-theme-maofan_1.3.3-r1_all.ipk
uci set luci.main.mediaurlbase='/luci-static/maofan'
uci commit luci
rm -f /tmp/luci-indexcache.*
/etc/init.d/rpcd reload
```

然后重新登录，打开「主页」右上角设置按钮，在「侧边栏菜单」中勾选/取消勾选即可。
