'use strict';
import * as fs from 'fs';
import { cursor } from 'uci';

const CACHE = '/tmp/maofan-services.json';
const CACHE_TTL = 10;

function read_all(p, max_bytes) {
	let out = '';
	let remaining = max_bytes;
	while (remaining > 0) {
		let chunk = p.read(min(16384, remaining));
		if (chunk == null || !length(chunk))
			break;
		out += chunk;
		remaining -= length(chunk);
	}
	return out;
}

function http_text(url, timeout, max_bytes) {
	let cmd = "curl -s -m " + timeout + " '" + url + "' 2>/dev/null";
	let p = fs.popen(cmd, 'r');
	if (!p)
		return '';
	let out = read_all(p, max_bytes ?? 65536);
	p.close();
	return out;
}

function http_json(url, timeout, max_bytes) {
	let out = http_text(url, timeout, max_bytes);
	if (!length(trim(out)))
		return null;
	try {
		return json(out);
	} catch (e) {
		return null;
	}
}

function http_text_auth(url, timeout, max_bytes, secret) {
	let auth = '';
	if (length(secret))
		auth = " -H 'Authorization: Bearer " + secret + "'";
	let cmd = "curl -s -m " + timeout + auth + " '" + url + "' 2>/dev/null";
	let p = fs.popen(cmd, 'r');
	if (!p)
		return '';
	let out = read_all(p, max_bytes ?? 65536);
	p.close();
	return out;
}

function http_json_auth(url, timeout, max_bytes, secret) {
	let out = http_text_auth(url, timeout, max_bytes, secret);
	if (!length(trim(out)))
		return null;
	try {
		return json(out);
	} catch (e) {
		return null;
	}
}

function read_openclash_secret(path) {
	let raw = fs.readfile(path) ?? '';
	let m = match(raw, /secret:[[:space:]]*([^\n]+)/);
	if (!m)
		return '';
	return trim(replace(m[1], /^["']|["']$/g, ''));
}

function read_openclash_controller(path) {
	let raw = fs.readfile(path) ?? '';
	let m = match(raw, /external-controller:[[:space:]]*["']?([^\n"']+)/);
	if (!m)
		return null;
	let parts = split(trim(m[1]), ':');
	return { host: trim(parts[0] ?? ''), port: trim(parts[1] ?? '') };
}

function push_unique(arr, value) {
	let v = trim('' + (value ?? ''));
	if (!length(v))
		return;
	for (let x in arr) {
		if (x === v)
			return;
	}
	push(arr, v);
}

function openclash_api() {
	let cfg = cursor();
	let enabled = (cfg.get('openclash', 'config', 'enable') ?? '0') == '1';
	if (!enabled)
		return null;
	let port = trim('' + (cfg.get('openclash', 'config', 'cn_port') ?? '9090'));
	if (!length(port))
		port = '9090';
	let secrets = [];
	let config_path = trim('' + (cfg.get('openclash', 'config', 'config_path') ?? ''));
	let controller = null;

	push_unique(secrets, cfg.get('maofan', 'main', 'openclash_secret'));
	let uci_keys = ['secret', 'api_secret', 'external_controller_secret'];
	for (let k in uci_keys)
		push_unique(secrets, cfg.get('openclash', 'config', k));

	if (length(config_path)) {
		push_unique(secrets, read_openclash_secret(config_path));
		controller = read_openclash_controller(config_path);
		let parts = split(config_path, '/');
		let base = parts[length(parts) - 1];
		if (length(base)) {
			let gen = '/etc/openclash/' + base;
			if (gen != config_path) {
				push_unique(secrets, read_openclash_secret(gen));
				if (!controller)
					controller = read_openclash_controller(gen);
			}
		}
	}

	let dir = '/etc/openclash/config';
	let list = null;
	if (fs.lsdir)
		list = fs.lsdir(dir) ?? [];
	if (list) {
		for (let f in list) {
			if (!match(f, /\.ya?ml$/))
				continue;
			let path = dir + '/' + f;
			push_unique(secrets, read_openclash_secret(path));
			if (!controller)
				controller = read_openclash_controller(path);
		}
	}

	let paths = [
		'/etc/openclash/test.yaml',
		'/etc/openclash/config.yaml',
		'/etc/openclash/openclash.yaml',
		'/etc/openclash/running.yaml',
		'/etc/openclash/config/config.yaml',
		'/etc/openclash/config/config.yml'
	];
	for (let i = 0; i < length(paths); i++) {
		push_unique(secrets, read_openclash_secret(paths[i]));
		if (!controller)
			controller = read_openclash_controller(paths[i]);
	}
	push_unique(secrets, fs.readfile('/etc/openclash/secret'));
	push(secrets, '');

	let hosts = [];
	let ports = [port];
	if (controller) {
		if (length(controller.host) && controller.host != '0.0.0.0' && controller.host != '::')
			push(hosts, controller.host);
		if (length(controller.port) && controller.port != port)
			push(ports, controller.port);
	}
	push(hosts, '127.0.0.1');
	push(hosts, 'localhost');
	let lan = trim('' + (cfg.get('network', 'lan', 'ipaddr') ?? ''));
	if (length(lan))
		push(hosts, lan);

	for (let s in secrets) {
		for (let p in ports) {
			for (let h in hosts) {
				let base = 'http://' + h + ':' + p;
				let raw = http_json_auth(base + '/version', 1, 4096, s);
				if (raw && raw.version)
					return { base: base, secret: s };
			}
		}
	}
	return null;
}

function num(value) {
	let n = +(value ?? 0);
	return (n == n) ? n : 0;
}

function read_cache() {
	let raw = fs.readfile(CACHE);
	if (!raw || !length(trim(raw)))
		return null;
	try {
		let obj = json(raw);
		return (obj && obj.generated != null) ? obj : null;
	} catch (e) {
		return null;
	}
}

function write_cache(obj) {
	let tmp = CACHE + '.new';
	if (fs.writefile(tmp, sprintf('%J', obj)))
		fs.rename(tmp, CACHE);
}

function mosdns_stats() {
	let cfg = cursor();
	let enabled = (cfg.get('mosdns', 'config', 'enabled') ?? '0') == '1';
	let result = {
		enabled,
		available: false,
		total_queries: 0,
		qps: 0,
		avg_latency_ms: 0,
		blocked_queries: 0,
		blocked_percentage: 0,
		cached_queries: 0,
		cached_percentage: 0
	};
	if (!enabled)
		return result;

	let api = trim('' + (cfg.get('mosdns', 'config', 'listen_port_api') ?? '9091'));
	if (!length(api))
		api = '9091';
	let raw = http_json('http://127.0.0.1:' + api + '/plugins/stats_collector/api/v1/stats', 2);
	if (!raw)
		return result;

	result.available = true;
	result.total_queries = num(raw.total_queries);
	result.qps = num(raw.qps);
	result.avg_latency_ms = num(raw.avg_latency_ms);
	result.blocked_queries = num(raw.blocked_queries);
	result.blocked_percentage = num(raw.blocked_percentage);
	result.cached_queries = num(raw.cached_queries);
	result.cached_percentage = num(raw.cached_percentage);
	return result;
}

function openclash_stats() {
	let cfg = cursor();
	let enabled = (cfg.get('openclash', 'config', 'enable') ?? '0') == '1';
	let api = enabled ? openclash_api() : null;
	let result = {
		enabled,
		available: false,
		upload: 0,
		download: 0,
		upload_total: 0,
		download_total: 0,
		connections: 0,
		latency: {
			baidu: null,
			netease: null,
			github: null,
			youtube: null
		}
	};
	if (!api)
		return result;

	let base = api.base;
	let secret = api.secret;
	let auth = length(secret) ? " -H 'Authorization: Bearer " + secret + "'" : '';
	let version = http_json_auth(base + '/version', 1, 4096, secret);
	if (!version || !version.version)
		return result;
	result.available = true;

	let conn = http_json_auth(base + '/connections', 1, 65536, secret);
	if (conn) {
		result.connections = length(conn.connections ?? []);
		result.upload_total = num(conn.uploadTotal);
		result.download_total = num(conn.downloadTotal);
	}

	let traffic = http_text_auth(base + '/traffic', 1, 8192, secret);
	let lines = split(traffic, /\n/);
	for (let i = length(lines) - 1; i >= 0; i--) {
		let line = trim(lines[i]);
		if (!length(line))
			continue;
		try {
			let item = json(line);
			result.upload = num(item.up);
			result.download = num(item.down);
			break;
		} catch (e) {}
	}

	let pBaidu = fs.popen("curl -s -m 2" + auth + " '" + base + "/proxies/PROXY/delay?url=https://www.baidu.com&timeout=2000' 2>/dev/null", 'r');
	let pNetease = fs.popen("curl -s -m 2" + auth + " '" + base + "/proxies/PROXY/delay?url=https://music.163.com&timeout=2000' 2>/dev/null", 'r');
	let pGithub = fs.popen("curl -s -m 2" + auth + " '" + base + "/proxies/PROXY/delay?url=https://github.com&timeout=2000' 2>/dev/null", 'r');
	let pYoutube = fs.popen("curl -s -m 2" + auth + " '" + base + "/proxies/PROXY/delay?url=https://www.youtube.com&timeout=2000' 2>/dev/null", 'r');

	function read_delay(p) {
		if (!p)
			return null;
		let out = read_all(p, 4096);
		p.close();
		try {
			let delay = json(out);
			return (delay && delay.delay != null) ? num(delay.delay) : null;
		} catch (e) {
			return null;
		}
	}

	result.latency.baidu = read_delay(pBaidu);
	result.latency.netease = read_delay(pNetease);
	result.latency.github = read_delay(pGithub);
	result.latency.youtube = read_delay(pYoutube);

	return result;
}

function openclash_connections() {
	let cfg = cursor();
	let enabled = (cfg.get('openclash', 'config', 'enable') ?? '0') == '1';
	let api = enabled ? openclash_api() : null;
	let result = {
		enabled,
		available: false,
		upload_total: 0,
		download_total: 0,
		connections: []
	};
	if (!api)
		return result;

	let raw = http_json_auth(api.base + '/connections', 2, 1048576, api.secret);
	if (!raw || raw.message)
		return result;
	result.available = true;
	result.upload_total = num(raw.uploadTotal);
	result.download_total = num(raw.downloadTotal);
	result.connections = raw.connections ?? [];
	let proxies = http_json_auth(api.base + '/proxies', 1, 262144, api.secret);
	let rules = http_json_auth(api.base + '/rules', 1, 131072, api.secret);
	result.proxies = proxies?.proxies ?? {};
	result.rules = rules?.rules ?? [];
	return result;
}

function collect() {
	return {
		generated: time(),
		mosdns: mosdns_stats(),
		openclash: openclash_stats()
	};
}

if (ARGV[0] == 'connections') {
	print(openclash_connections(), '\n');
	exit(0);
}

if (ARGV[0] == 'refresh') {
	write_cache(collect());
	exit(0);
}

let cached = read_cache();
if (!cached) {
	cached = collect();
	write_cache(cached);
	print(cached, '\n');
	exit(0);
}

if (time() - num(cached.generated) > CACHE_TTL) {
	system('/bin/sh -c \'ucode /usr/share/maofan/services.uc refresh >/dev/null 2>&1 &\'');
}

print(cached, '\n');
