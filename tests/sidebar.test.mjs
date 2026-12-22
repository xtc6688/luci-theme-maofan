import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const read = (rel) => readFileSync(resolve(root, rel), 'utf8');

const menu = JSON.parse(read('packages/luci-app-maofan/root/usr/share/luci/menu.d/zzz-luci-app-maofan.json'));
assert.equal(menu['admin/dashboard'].order, 0, 'dashboard must win the firstchild redirect over quickstart');

const header = read('packages/luci-theme-maofan/ucode/template/themes/maofan/header.ut');
assert.match(header, /MAOFAN_SIDEBAR_HIDDEN/, 'header must expose the persisted hidden menu list');

const menuJs = read('packages/luci-theme-maofan/htdocs/luci-static/resources/menu-maofan.js');
assert.match(menuJs, /data-mf-menu-path/, 'menu renderer must tag top-level entries with a stable path');

const themeJs = read('packages/luci-theme-maofan/htdocs/luci-static/maofan/theme.js');
assert.match(themeJs, /maofan-sidebar-hidden-changed/, 'theme must react to visibility changes');
assert.match(themeJs, /mf-menu-hidden/, 'theme must apply the hidden class');
assert.match(themeJs, /pathIsHidden/, 'theme must match quickstart and network guide path prefixes');
assert.match(themeJs, /hiddenRetry/, 'theme must re-apply visibility after late menu renders');

const settingsSave = read('packages/maofan-data/root/usr/share/maofan/settings_save.uc');
assert.match(settingsSave, /sidebar_hidden/, 'settings backend must persist sidebar visibility');

const dashboard = read('packages/luci-app-maofan/htdocs/luci-static/resources/maofan/dashboard.js');
assert.match(dashboard, /populateSidebarOptions/, 'settings modal must populate the two sidebar toggles');
assert.match(dashboard, /collectSidebarHidden/, 'settings modal must submit the two sidebar toggles');
assert.match(dashboard, /关闭首页功能/, 'settings modal must expose the quickstart toggle');
assert.match(dashboard, /关闭网络向导/, 'settings modal must expose the network guide toggle');

console.log('Passed dashboard redirect and sidebar visibility checks');
