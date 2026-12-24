'use strict';
import * as fs from 'fs';
import { cursor } from 'uci';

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

function num(value) {
	let n = +(value ?? 0);
	return (n == n) ? n : 0;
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
	let port = trim('' + (cfg.get('openclash', 'config', 'cn_port') ?? '9090'));
	if (!length(port))
		port = '9090';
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
	if (!enabled)
		return result;

	let base = 'http://127.0.0.1:' + port;
	let version = http_json(base + '/version', 2);
	if (!version)
		return result;
	result.available = true;

	let conn = http_json(base + '/connections', 2);
	if (conn) {
		result.connections = length(conn.connections ?? []);
		result.upload_total = num(conn.uploadTotal);
		result.download_total = num(conn.downloadTotal);
	}

	let traffic = http_text(base + '/traffic', 1, 8192);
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

	let tests = {
		baidu: 'https://www.baidu.com',
		netease: 'https://music.163.com',
		github: 'https://github.com',
		youtube: 'https://www.youtube.com'
	};
	for (let name in tests) {
		let url = base + '/proxies/PROXY/delay?url=' + tests[name] + '&timeout=5000';
		let delay = http_json(url, 6);
		result.latency[name] = (delay && delay.delay != null) ? num(delay.delay) : null;
	}

	return result;
}

print({
	mosdns: mosdns_stats(),
	openclash: openclash_stats()
}, '\n');
