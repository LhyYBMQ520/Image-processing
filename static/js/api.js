/* 后端 API 客户端 */
const API = {
  async _json(res) {
    let body = null;
    try { body = await res.json(); } catch (e) {}
    if (!res.ok) {
      const detail = (body && body.detail) ? (typeof body.detail === 'string' ? body.detail : JSON.stringify(body.detail)) : ('请求失败 (' + res.status + ')');
      throw new Error(detail);
    }
    return body;
  },

  async getTools() {
    return this._json(await fetch('/api/tools'));
  },

  async upload(files) {
    const fd = new FormData();
    for (const f of files) fd.append('files', f);
    const res = await fetch('/api/upload', { method: 'POST', body: fd });
    const body = await this._json(res);
    return body.files;
  },

  async process(toolId, fileIds, params) {
    const res = await fetch(`/api/process/${toolId}`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ files: fileIds, params }),
    });
    return this._json(res);
  },

  async zip(fileIds) {
    const res = await fetch('/api/zip', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ files: fileIds }),
    });
    return this._json(res);
  },
};
