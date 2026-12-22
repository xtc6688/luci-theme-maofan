from pathlib import Path, PurePosixPath
import tarfile
import json
import re

UC_IMPORT_RE = re.compile(r'''from\s+['"](\./[^'"]+\.uc)['"]''')

root = Path(__file__).resolve().parents[1]
for pkg in sorted((root / 'dist').glob('*.ipk')):
	with tarfile.open(pkg) as t:
		with tarfile.open(fileobj=t.extractfile('./data.tar.gz')) as d:
			members = {PurePosixPath(m.name).as_posix(): m for m in d.getmembers()}
			for name, m in members.items():
				assert '..' not in PurePosixPath(name).parts and not PurePosixPath(name).is_absolute()
				if not m.isfile():
					continue
				assert all(parent.as_posix() in members for parent in PurePosixPath(name).parents if parent.as_posix() != '.'), (pkg, name)
				if name.endswith('.json'):
					json.loads(d.extractfile(m).read())
				if name.endswith('.uc'):
					src = d.extractfile(m).read().decode('utf-8', errors='replace')
					base_dir = PurePosixPath(name).parent
					for rel in UC_IMPORT_RE.findall(src):
						dep = (base_dir / rel[2:]).as_posix()
						assert dep in members, f'{pkg.name}: {name} imports missing local module {dep}'
				if (
					'libexec/rpcd/' in name
					or name.endswith('maofan-run')
					or '/uci-defaults/' in name
					or 'etc/init.d/' in name
				):
					assert m.mode == 0o755, (name, oct(m.mode))
	print('OK', pkg.name)
