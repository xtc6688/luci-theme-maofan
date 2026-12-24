#!/usr/bin/env python3
"""Build the iStoreOS all-in-one opkg package and self-extracting installer."""
from pathlib import Path, PurePosixPath
import hashlib
import io
import tarfile
import time
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'dist'
OUT.mkdir(exist_ok=True)
VERSION = '1.3.6-r1'
BUILD_MTIME = int(time.time())

STUN_VERSION = '1.3.2'
STUN_URL = f'https://github.com/huladabang/luci-theme-maofan/releases/download/v{STUN_VERSION}'
STUN_DIR = OUT / 'maofan-stun-bin'
STUN_NAMES = {
	'amd64': 'maofan-stun-linux-amd64',
	'386': 'maofan-stun-linux-386',
	'arm64': 'maofan-stun-linux-arm64',
	'armv7': 'maofan-stun-linux-armv7',
	'mips': 'maofan-stun-linux-mips',
	'mipsel': 'maofan-stun-linux-mipsel',
	'riscv64': 'maofan-stun-linux-riscv64',
}
STUN_SHA256 = {
	'amd64': '579c03912047c70a38f00509ea26bde78498da6013bc1e39d7375cec669fb3ae',
	'386': 'f26825e3c89b00333e4718846bd0ae9e0243553eaeb9ad2164ea06c2ff289929',
	'arm64': 'e6497494610f0acac4e0a36a36ee91b84889eea4edff85dc61e28d0237bbca15',
	'armv7': 'b204634ff681e511bd10cff0133692c6d51068f073059f63cfa37dac10bca77b',
	'mips': '7795cb462efe5d136729235f8f412da39e7d80b7127502af9b142bc9d3d40691',
	'mipsel': '867106f4d08f9cd13acf38785e3aa3dd2fca37e03de40b5541766c30b5aecd21',
	'riscv64': 'c0f9ccccf2fe259fccb5132f92071ff0df54347d2b9013ab7a7099a5214eed99',
}


def sha256(data):
	return hashlib.sha256(data).hexdigest()


def ensure_stun():
	STUN_DIR.mkdir(parents=True, exist_ok=True)
	for arch, name in STUN_NAMES.items():
		path = STUN_DIR / name
		if not path.exists():
			req = urllib.request.Request(STUN_URL + '/' + name, headers={'User-Agent': 'maofan-build'})
			with urllib.request.urlopen(req, timeout=60) as response:
				path.write_bytes(response.read())
		digest = sha256(path.read_bytes())
		if digest != STUN_SHA256[arch]:
			raise SystemExit(f'STUN checksum mismatch: {name} ({digest})')


def archive(items):
	buffer = io.BytesIO()
	with tarfile.open(fileobj=buffer, mode='w:gz', format=tarfile.USTAR_FORMAT) as tar:
		directories = set()
		for name, _, _ in items:
			parent = PurePosixPath(name).parent
			while str(parent) not in ('.', '/'):
				directories.add(str(parent))
				parent = parent.parent
		for directory in sorted(directories, key=lambda p: (len(PurePosixPath(p).parts), p)):
			info = tarfile.TarInfo('./' + directory)
			info.type = tarfile.DIRTYPE
			info.mode = 0o755
			info.uid = info.gid = 0
			info.mtime = BUILD_MTIME
			tar.addfile(info)
		for name, data, mode in items:
			info = tarfile.TarInfo(name)
			info.size = len(data)
			info.mode = mode
			info.uid = info.gid = 0
			info.mtime = BUILD_MTIME
			tar.addfile(info, io.BytesIO(data))
	return buffer.getvalue()


def is_executable(path):
	return (
		'/libexec/maofan-run' in path
		or '/libexec/maofan-upgrade.sh' in path
		or '/libexec/rpcd/maofan' in path
		or path == 'usr/libexec/maofan-stun'
		or path.startswith('usr/libexec/maofan-stun.bin/')
		or path.startswith('etc/init.d/')
		or '/uci-defaults/' in path
	)


def add_tree(files, base, prefix):
	if not base.exists():
		return
	for item in sorted(base.rglob('*')):
		if not item.is_file():
			continue
		rel = item.relative_to(base)
		if any(part.startswith('.') for part in rel.parts):
			continue
		path = prefix + rel.as_posix()
		if path in files:
			raise SystemExit(f'duplicate package path: {path}')
		mode = 0o755 if is_executable(path) else 0o644
		files[path] = (item.read_bytes(), mode)


def collect_files():
	files = {}
	add_tree(files, ROOT / 'packages/maofan-data/root', '')
	add_tree(files, ROOT / 'packages/luci-app-maofan/root', '')
	add_tree(files, ROOT / 'packages/luci-theme-maofan/root', '')
	add_tree(files, ROOT / 'packages/luci-app-maofan/htdocs', 'www/')
	add_tree(files, ROOT / 'packages/luci-theme-maofan/htdocs', 'www/')
	add_tree(files, ROOT / 'packages/luci-theme-maofan/ucode/template', 'usr/share/ucode/luci/template/')

	wrapper = (ROOT / 'packages/maofan-istoreos/files/maofan-stun').read_bytes()
	files['usr/libexec/maofan-stun'] = (wrapper, 0o755)
	for arch, name in STUN_NAMES.items():
		data = (STUN_DIR / name).read_bytes()
		files[f'usr/libexec/maofan-stun.bin/maofan-stun-linux-{arch}'] = (data, 0o755)
	return files


POSTINST = '''#!/bin/sh
[ -n "${APK_INSTROOT:-}${IPKG_INSTROOT:-}" ] && exit 0

uci -q set luci.themes.Maofan=/luci-static/maofan
uci -q set luci.main.mediaurlbase=/luci-static/maofan
uci commit luci

rm -rf /tmp/luci-indexcache* /tmp/luci-modulecache /tmp/luci-template-cache*
[ -f /usr/lib/opkg/status ] && touch /usr/lib/opkg/status 2>/dev/null || true
[ -f /lib/apk/db/installed ] && touch /lib/apk/db/installed 2>/dev/null || true
/etc/init.d/rpcd reload >/dev/null 2>&1 || true
/etc/init.d/maofan-collector enable >/dev/null 2>&1 || true
/etc/init.d/maofan-collector restart >/dev/null 2>&1 || true
exit 0
'''

POSTRM = '''#!/bin/sh
[ -n "${APK_INSTROOT:-}${IPKG_INSTROOT:-}" ] && exit 0
[ "$1" = upgrade ] && exit 0

/etc/init.d/maofan-collector stop >/dev/null 2>&1 || true
/etc/init.d/maofan-collector disable >/dev/null 2>&1 || true

uci -q delete luci.themes.Maofan
if [ "$(uci -q get luci.main.mediaurlbase)" = /luci-static/maofan ]; then
	for theme in istore istoreos bootstrap argon; do
		if [ -d "/www/luci-static/$theme" ]; then
			uci set luci.main.mediaurlbase="/luci-static/$theme"
			break
		fi
	done
fi
uci commit luci

rm -f /tmp/maofan-history.json /tmp/maofan-history.json.new
exit 0
'''

RUN_SCRIPT = '''#!/bin/sh
# MaoFan iStoreOS all-in-one installer (opkg + apk).
set -eu

[ "$(id -u)" = 0 ] || { echo "请用 root 运行：sh maofan-istoreos-auto.run" >&2; exit 1; }

SELF=$0
case "$SELF" in
	*/*) ;;
	*) SELF=$(command -v "$SELF" 2>/dev/null || printf '%s' "$SELF") ;;
esac

PAYLOAD_LINE=$(awk '/^#__MAOFAN_PAYLOAD__$/ { print NR + 1; exit }' "$SELF")
if [ -z "$PAYLOAD_LINE" ]; then
	echo "maofan-istoreos: payload not found" >&2
	exit 1
fi

TMP=$(mktemp -d /tmp/maofan-istoreos.XXXXXX)
cleanup() { rm -rf "$TMP"; }
trap cleanup EXIT INT TERM

tail -n +"$PAYLOAD_LINE" "$SELF" | tar -xzf - -C "$TMP"

# Remove stale iStore offline install records for MaoFan so the new install
# generates a fresh record instead of showing the old 1.3.5 entry.
if [ -d /usr/share/istore/run-records ]; then
	echo "[*] 清理旧的 iStore 离线安装记录..."
	for f in /usr/share/istore/run-records/*.txt; do
		[ -f "$f" ] || continue
		if grep -q '"file":"maofan-istoreos' "$f" 2>/dev/null; then
			rm -f "$f"
		fi
	done
fi

if command -v opkg >/dev/null 2>&1; then
	echo "[*] 检测到 opkg，安装 IPK..."
	if ! opkg install "$TMP/package.ipk"; then
		echo "[*] 依赖缺失，尝试 opkg update 后重试..."
		opkg update
		opkg install "$TMP/package.ipk"
	fi
elif command -v apk >/dev/null 2>&1; then
	echo "[*] 检测到 apk，解压安装..."
	mkdir -p "$TMP/root"
	tar -xzf "$TMP/data.tar.gz" -C "$TMP/root"
	(cd "$TMP/root" && find . -type f | while read -r f; do
		case "$f" in
			./etc/config/maofan)
				[ -f "/$f" ] && continue
				;;
		esac
		mkdir -p "/$(dirname "$f")"
		cp -pf "$f" "/$f"
	done)
	sh "$TMP/postinst"
else
	echo "maofan-istoreos: 未检测到 opkg/apk" >&2
	exit 1
fi

# The apk file-copy install path does not update /lib/apk/db/installed, so
# is-opkg dotrun cannot detect a package-list change and would not create an
# offline-install record. Create the record explicitly for apk systems.
if command -v apk >/dev/null 2>&1 && [ -d /usr/share/istore/run-records ]; then
	TS=$(date +%s)
	MD5=$(md5sum "$SELF" 2>/dev/null | awk '{print $1}')
	[ -n "$MD5" ] || MD5="$TS"
	ID="$TS-$MD5"
	FILE=$(basename "$SELF")
	REC="/usr/share/istore/run-records/$ID.txt"
	if [ ! -f "$REC" ]; then
		{
			printf '{"id":"%s","ts":%s,"md5":"%s","file":"%s"}\n' "$ID" "$TS" "$MD5" "$FILE"
			echo "maofan-istoreos"
		} > "$REC"
	fi
fi

echo "[*] 安装完成。请重新登录 LuCI。"
echo "    主页右上角设置 -> 侧边栏功能，可关闭首页/网络向导。"
exit 0
#__MAOFAN_PAYLOAD__
'''


def build_ipk(files):
	control = (
		f'Package: maofan-istoreos\n'
		f'Version: {VERSION}\n'
		f'Architecture: all\n'
		f'Depends: luci-base, rpcd, ucode, ucode-mod-fs, ucode-mod-ubus, ucode-mod-uci\n'
		f'Section: luci\n'
		f'License: Apache-2.0\n'
		f'Description: MaoFan dashboard and theme all-in-one package for iStoreOS\n'
		f'Installed-Size: {sum(len(data) for data, _ in files.values())}\n'
	)
	controls = [
		('./control', control.encode(), 0o644),
		('./postinst', POSTINST.encode(), 0o755),
		('./postrm', POSTRM.encode(), 0o755),
		('./conffiles', b'/etc/config/maofan\n', 0o644),
	]
	data_items = [('./' + path, data, mode) for path, (data, mode) in sorted(files.items())]
	data_tar = archive(data_items)
	ipk = archive([
		('./debian-binary', b'2.0\n', 0o644),
		('./control.tar.gz', archive(controls), 0o644),
		('./data.tar.gz', data_tar, 0o644),
	])
	return ipk, data_tar


def build_run(ipk, data_tar):
	payload = archive([
		('./package.ipk', ipk, 0o644),
		('./data.tar.gz', data_tar, 0o644),
		('./postinst', POSTINST.encode(), 0o755),
		('./postrm', POSTRM.encode(), 0o755),
		('./conffiles', b'/etc/config/maofan\n', 0o644),
	])
	return RUN_SCRIPT.encode() + payload


def verify_ipk(path):
	with tarfile.open(path) as tar:
		with tarfile.open(fileobj=tar.extractfile('./data.tar.gz')) as data:
			names = {m.name for m in data.getmembers()}
			for required in (
				'./etc/config/maofan',
				'./usr/libexec/maofan-stun',
				'./usr/libexec/maofan-stun.bin/maofan-stun-linux-amd64',
				'./usr/share/ucode/luci/template/themes/maofan/header.ut',
				'./www/luci-static/maofan/theme.js',
				'./www/luci-static/resources/maofan/dashboard.js',
			):
				if required not in names:
					raise SystemExit(f'missing from IPK: {required}')
			for name in names:
				if name.endswith('maofan-stun') or '/maofan-stun.bin/' in name or '/init.d/' in name or '/uci-defaults/' in name:
					member = data.getmember(name)
					if member.mode & 0o111 == 0:
						raise SystemExit(f'not executable: {name}')


def verify_run(path):
	data = path.read_bytes()
	marker = b'#__MAOFAN_PAYLOAD__\n'
	pos = data.find(marker)
	if pos < 0:
		raise SystemExit('run payload marker missing')
	payload = data[pos + len(marker):]
	with tarfile.open(fileobj=io.BytesIO(payload), mode='r:gz') as tar:
		names = {m.name for m in tar.getmembers()}
		for required in ('./package.ipk', './data.tar.gz', './postinst'):
			if required not in names:
				raise SystemExit(f'missing from run payload: {required}')


def main():
	ensure_stun()
	files = collect_files()
	ipk, data_tar = build_ipk(files)
	ipk_path = OUT / f'maofan-istoreos_{VERSION}_all.ipk'
	ipk_path.write_bytes(ipk)
	verify_ipk(ipk_path)

	run = build_run(ipk, data_tar)
	run_path = OUT / f'maofan-istoreos-auto_{VERSION}.run'
	run_path.write_bytes(run)
	verify_run(run_path)

	sums = OUT / 'SHA256SUMS-istoreos.txt'
	lines = []
	for path in (ipk_path, run_path):
		lines.append(f'{sha256(path.read_bytes())}  {path.name}')
	sums.write_text('\n'.join(lines) + '\n', encoding='utf-8')

	print(ipk_path.name, len(ipk))
	print(run_path.name, len(run))
	print(sums.name)


if __name__ == '__main__':
	main()
