# Phase 6.4 — Performance & Security Review

สถานะ: **AUTOMATED REVIEW VERIFIED — no known dependency CVEs / no Bandit medium-high findings**

## Threat model และ trust boundaries
| พื้นที่ | ความเสี่ยง | Control ที่ตรวจแล้ว |
|---|---|---|
| Local HTTP server | remote browser/host abuse, CSRF, DNS rebinding | bind เฉพาะ 127.0.0.1, Host/Origin checks, request-size limit |
| Project paths/assets | traversal, symlink escape, invalid media | path containment, symlink guards, image byte/type/dimension validation, SHA-256 |
| Backup/restore | ZIP Slip, duplicate path, symlink, checksum tampering | safe archive path validation, case collision checks, manifest hashes, staged restore |
| Process execution | shell injection, hung FFmpeg/ComfyUI | no production `shell=True`, bounded arguments/timeouts, actionable failures |
| External provider/redirect | credential forwarding, oversized response | bounded response, redirect credential policy, explicit provider configuration |
| Colab/ComfyUI worker | accidental network exposure | ComfyUI binds loopback; model downloads use pinned recipe URLs, size and SHA-256 checks |
| Logs/diagnostics | leak prompts, tokens, workspace path | omit request bodies/query strings/secrets; diagnostics returns safe summary only |

## Automated security evidence
- `pip-audit -r requirements.txt`: **0 known vulnerabilities**
- `pip-audit -r requirements-security.txt`: **0 known vulnerabilities**
- `npm audit --audit-level=high`: **0 vulnerabilities**
- Bandit `-ll -ii`: **0 medium/high findings**; network URL suppressions are documented with fixed-URL/hash rationale
- Phase 6 security contract tests: **8/8 PASS**
- Full unit regression: **292/292 PASS** on Python 3.11 and 3.12
- UTF-8 scan of frontend sources: no replacement character / common mojibake markers

## Performance baseline
วัดด้วย read-only GET requests 7 รอบต่อ route บน macOS 27.3 ARM64, Python 3.11.18; เป็น single-user local measurement ไม่ใช่ load test.
| Workload | ขนาดข้อมูล | Startup | Board graph median | Asset registry median |
|---|---:|---:|---:|---:|
| Small — `examples/yuna` | 1 shot, 1 asset, 2.59 MB | 185.4 ms | 2.86 ms | 16.16 ms |
| Medium — `examples/second-verse` | 6 shots, 13 assets, 25.35 MB | 106.7 ms | 15.26 ms | 118.36 ms |
| Large stress fixture | 120 shots, 13 assets, 25.35 MB | 91.5 ms | 18.35 ms | 136.27 ms |

- Large workload เป็น synthetic stress fixture ที่ขยาย shot records จาก bundled example; ไม่ใช่ข้อมูลผู้ใช้ และถูกลบหลังวัดผล
- Raw JSON evidence: `docs/reports/phase6-performance-baseline.json`, `phase6-performance-yuna.json`, `phase6-performance-large-stress.json`

## ข้อจำกัดและ residual risks
- Audit นี้เป็น source/dependency/automated test review ไม่ใช่ third-party penetration test หรือ security certification
- Performance test เป็น local, single-user, 7 iterations; ยังไม่ใช่ concurrent load/soak test
- Real Colab GPU/remote provider test เป็น Phase 3 gate แยกต่างหาก ไม่ถูกนับว่าผ่านจาก offline tests
- ควรทบทวน dependency advisories ซ้ำก่อนสร้าง release tag
