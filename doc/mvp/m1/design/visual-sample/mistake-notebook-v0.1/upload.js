window.openUpload = function openUpload(onConfirm, isCollected) {
  const { nbIcon: icon, nbMath: math, nbDiagram: diagram } = window;
  const sheet = [
    { stem: '一桶油取出 24 升，还剩原来的 2/5。这桶油原来有多少升？', parts: [], diagram: '' },
    { stem: '小林读了 36 页，正好读了全书的 3/5。这本书有多少页？', parts: [], diagram: '' },
    { stem: '看图，学校花坛一共有多少盆花？', parts: [], diagram: 'strip' },
    {
      stem: '果园里有 48 棵桃树，占果树总数的 3/8，其余都是梨树。',
      parts: ['果园里一共有多少棵果树？', '梨树有多少棵？', '梨树占果树总数的几分之几？'],
      diagram: ''
    },
    { stem: '一辆汽车行驶了 72 千米，还剩全程的 1/4。全程有多少千米？', parts: [], diagram: '' }
  ];
  const collected = isCollected || (item => item.stem === sheet[0].stem);
  const dialog = document.createElement('dialog');
  dialog.id = 'nb-upload';
  dialog.setAttribute('aria-labelledby', 'up-title');
  const find = selector => dialog.querySelector(selector);
  const all = selector => [...dialog.querySelectorAll(selector)];
  const question = item => math(item.stem) + item.parts.map((part, i) =>
    `<span class="up-part">（${i + 1}）${math(part)}</span>`).join('');
  const candidates = sheet.slice(0, 4);
  const selected = new Set();
  let preview = '';
  let supplemented = false;
  let cropIndex;
  let timer;

  dialog.innerHTML = `
    <div class="up-heading">
      <h2 id="up-title" tabindex="-1">拍照或上传</h2>
      <button class="up-close" aria-label="关闭">${icon('close', 22)}</button>
    </div>
    <div class="up-picker">
      <div class="up-drop">
        <div class="up-art">${icon('image', 41)}</div>
        <strong>一张照片可以拍多道题</strong>
        <span>拍全题干、小问和配图，记得裁去姓名和学校。</span>
        <img class="up-preview" hidden alt="本机照片预览">
        <div class="up-actions">
          <button class="btn primary" data-photo="camera">${icon('camera')}拍照</button>
          <button class="btn" data-photo="file">${icon('image')}选择图片</button>
        </div>
      </div>
      <div class="up-example">
        <span role="status">交互原型仅预览本机照片，可用示例体验识别和收录。</span>
        <button class="up-link">${icon('upload', 17)}使用示例照片</button>
      </div>
    </div>
    <div class="up-compare" hidden>
      <div class="up-original">
        <div class="up-bar"><strong>原图 · 示例照片</strong>
          <button class="up-link up-crop">${icon('crop', 17)}框选补识别</button>
        </div>
        <div class="up-photo">
          <div class="up-paper">
            <div class="up-sheet-heading">分数除法练习</div>
            ${sheet.map((item, i) => `
              <div class="up-print">
                <b>${i + 1}.</b><span>${question(item)}</span>
                ${item.diagram ? `<div class="up-covered">${diagram()}
                  <svg viewBox="0 0 250 60" aria-hidden="true">
                    <path d="M8 21Q167 -1 31 26T96 20T67 32T121 22M15 30L125 9L32 32L195 14L72 28L226 16M98 37L223 29L175 29"/>
                  </svg></div>` : ''}
              </div>`).join('')}
            <div class="up-box" hidden></div>
          </div>
          <div class="up-extra" hidden><strong>第 3 题补图</strong>${diagram()}</div>
        </div>
        <div class="up-crop-tools" hidden>
          <span role="status"></span>
          <button class="btn primary" disabled>重新识别</button>
        </div>
      </div>
      <div class="up-results">
        <div class="up-bar"><strong role="status"></strong><span>核对后勾选要收录的整道题</span></div>
        <div class="up-list"></div>
      </div>
    </div>
    <div class="up-footer" hidden>
      <span role="status"></span>
      <button class="btn up-cancel">取消</button>
      <button class="btn primary up-submit" disabled>确认收录</button>
    </div>
    <input type="file" accept="image/*" hidden>`;
  const input = find('[type=file]');
  const paper = find('.up-paper');
  const rows = all('.up-print');
  const box = find('.up-box');
  const cropTools = find('.up-crop-tools');
  const submit = find('.up-submit');
  const list = find('.up-list');

  function releasePreview() {
    if (preview) URL.revokeObjectURL(preview);
    preview = '';
  }

  function choosePhoto(source) {
    input.removeAttribute('capture');
    if (source === 'camera') input.setAttribute('capture', 'environment');
    input.value = '';
    input.onchange = () => {
      const file = input.files[0];
      if (!file || !dialog.open) return;
      const area = find(source === 'extra' ? '.up-supplement' : '.up-picker');
      if (!area) return;
      const img = area.querySelector('img');
      const note = area.querySelector('[role=status]');
      releasePreview();
      img.onerror = () => {
        img.hidden = true;
        note.textContent = '图片无法打开，请重新选择。';
      };
      preview = URL.createObjectURL(file);
      img.src = preview;
      img.hidden = false;
      note.textContent = '照片仅在本机预览，未上传。请使用示例体验识别。';
    };
    input.click();
  }

  function updateSelection() {
    find('.up-footer span').textContent = `已选 ${selected.size} 题 · 只保存题目和必要配图`;
    const editing = !!find('.up-editor');
    submit.disabled = !selected.size || editing;
    find('.up-crop').disabled = editing || !list.children.length;
  }

  function showItem(index, focus = false) {
    const item = candidates[index];
    const missing = item.diagram && !supplemented;
    const duplicate = !missing && collected(item);
    if (missing) selected.delete(index);
    const row = list.children[index] || list.appendChild(document.createElement('div'));
    const number = `第 ${index + 1} 题`;
    row.className = 'up-item';
    row.innerHTML = `
      <label><input type="checkbox" aria-label="收录${number}" ${missing ? 'disabled' : ''}
        ${selected.has(index) ? 'checked' : ''}>
        <span><strong>${number}</strong>
          ${duplicate ? '<span class="up-existing">已在本中</span>' : ''}
          <span class="up-text">${question(item)}</span>
          ${item.diagram && !missing ? diagram() : ''}
        </span>
      </label>
      <button class="up-link up-edit" aria-label="更正${number}">${icon('edit', 15)}更正</button>
      ${missing ? `<div class="up-warning">
        <span>笔迹遮住了线段图，请补图。</span>
        <button class="up-link">${icon('plus', 16)}补图</button>
      </div>` : ''}`;
    const check = row.querySelector('input');
    check.onchange = () => {
      if (check.checked) selected.add(index);
      else selected.delete(index);
      updateSelection();
    };
    row.querySelector('.up-edit').onclick = () => editItem(row, index);
    if (missing) row.querySelector('.up-warning button').onclick = () => supplement(row, index);
    if (focus) {
      row.scrollIntoView({ block: 'nearest' });
      if (check.disabled) find('#up-title').focus({ preventScroll: true });
      else check.focus({ preventScroll: true });
    }
    updateSelection();
  }

  function editItem(row, index) {
    if (!cropTools.hidden) toggleCrop();
    const item = candidates[index];
    const fields = [item.stem, ...item.parts];
    row.innerHTML = `<form class="up-editor">
      <strong>更正第 ${index + 1} 题</strong>
      ${fields.map((_, i) => `<label>${i ? '小问 ' + i : '题干'}
        <textarea rows="${i ? 1 : 2}" required></textarea></label>`).join('')}
      <div class="up-actions">
        <button type="button" class="up-link">取消更正</button>
        <button class="btn primary">保存更正</button>
      </div></form>`;
    const textareas = [...row.querySelectorAll('textarea')];
    textareas.forEach((field, i) => {
      field.value = fields[i];
      field.oninput = () => field.setCustomValidity(field.value.trim() ? '' : '请保留完整题面。');
    });
    row.querySelector('button').onclick = () => showItem(index, true);
    row.querySelector('form').onsubmit = event => {
      event.preventDefault();
      const [stem, ...parts] = textareas.map(field => field.value.trim());
      candidates[index] = { ...item, stem, parts };
      showItem(index, true);
    };
    updateSelection();
    row.scrollIntoView({ block: 'nearest' });
    textareas[0].focus();
  }

  function supplement(row, index) {
    const area = row.querySelector('.up-warning');
    area.className = 'up-supplement';
    area.innerHTML = `<span role="status">拍清线段图上的数字，避开作答笔迹。本机图片只能预览。</span>
      <img hidden class="up-preview" alt="本机补图预览">
      <div class="up-actions"><button class="up-link">选择补图</button>
        <button class="btn">使用示例补图</button></div>`;
    area.querySelector('button').onclick = () => choosePhoto('extra');
    area.querySelector('.btn').onclick = () => {
      releasePreview();
      supplemented = true;
      const extra = find('.up-extra');
      extra.hidden = false;
      extra.scrollIntoView({ block: 'nearest' });
      showItem(index, true);
    };
    row.scrollIntoView({ block: 'nearest' });
    area.querySelector('.btn').focus();
  }

  function cropTarget(index) {
    cropIndex = index;
    rows.forEach((row, i) => row.classList.toggle('up-marked', i === index));
    cropTools.querySelector('button').disabled = index == null;
    cropTools.querySelector('span').textContent = index == null
      ? '拖动框选或点选原图中的一道题。' : `已框选第 ${index + 1} 题`;
  }

  function toggleCrop() {
    cropTools.hidden = !cropTools.hidden;
    paper.classList.toggle('up-cropping', !cropTools.hidden);
    find('.up-crop').innerHTML = cropTools.hidden ? icon('crop', 17) + '框选补识别' : '取消框选';
    rows.forEach(row => {
      row.tabIndex = cropTools.hidden ? -1 : 0;
      if (cropTools.hidden) row.removeAttribute('role');
      else row.setAttribute('role', 'button');
    });
    cropTarget(null);
  }

  rows.forEach((row, index) => {
    row.onkeydown = event => {
      if (cropTools.hidden || !['Enter', ' '].includes(event.key)) return;
      event.preventDefault();
      cropTarget(index);
      cropTools.querySelector('button').focus();
    };
  });
  paper.onpointerdown = start => {
    if (cropTools.hidden || start.button !== 0 || !start.isPrimary) return;
    paper.setPointerCapture(start.pointerId);
    const rect = paper.getBoundingClientRect();
    cropTarget(null);
    paper.onpointermove = event => {
      const x = Math.min(start.clientX, event.clientX) - rect.left;
      const y = Math.min(start.clientY, event.clientY) - rect.top;
      const w = Math.abs(start.clientX - event.clientX);
      const h = Math.abs(start.clientY - event.clientY);
      box.hidden = false;
      box.style.cssText = `left:${x}px;top:${y}px;width:${w}px;height:${h}px`;
    };
    paper.onpointerup = event => {
      const x = (start.clientX + event.clientX) / 2;
      const y = (start.clientY + event.clientY) / 2;
      const top = Math.min(start.clientY, event.clientY);
      const bottom = Math.max(start.clientY, event.clientY);
      const hit = rows.filter(row => {
        const r = row.getBoundingClientRect();
        const center = (r.top + r.bottom) / 2;
        return x >= r.left && x <= r.right && ((center >= top && center <= bottom) || (y >= r.top && y <= r.bottom));
      });
      if (hit.length === 1) cropTarget(rows.indexOf(hit[0]));
      else cropTools.querySelector('span').textContent = '请只框选一道题，再试一次。';
    };
    paper.onlostpointercapture = () => {
      box.hidden = true;
      paper.onpointermove = paper.onpointerup = null;
    };
  };
  find('.up-crop').onclick = toggleCrop;
  cropTools.querySelector('button').onclick = () => {
    const index = cropIndex;
    toggleCrop();
    if (!candidates[index]) candidates[index] = sheet[index];
    find('.up-results strong').textContent = `识别出 ${candidates.length} 题`;
    showItem(index, true);
  };

  all('[data-photo]').forEach(button => button.onclick = () => choosePhoto(button.dataset.photo));
  find('.up-example button').onclick = () => {
    releasePreview();
    find('.up-picker').hidden = true;
    find('.up-compare').hidden = find('.up-footer').hidden = false;
    dialog.classList.add('up-wide');
    find('#up-title').textContent = '核对题目';
    find('#up-title').focus();
    find('.up-results strong').textContent = '正在识别示例照片…';
    updateSelection();
    timer = setTimeout(() => {
      find('.up-results strong').textContent = `识别出 ${candidates.length} 题`;
      candidates.forEach((_, index) => showItem(index));
    }, 450);
  };
  submit.onclick = () => {
    if (!dialog.open || submit.disabled) return;
    const items = [];
    candidates.forEach((item, index) => {
      if (!selected.has(index)) return;
      const original = sheet[index];
      const edited = item.stem !== original.stem || item.parts.some((part, i) => part !== original.parts[i]);
      items.push({ ...item, edited });
    });
    submit.disabled = true;
    onConfirm(items);
    dialog.close();
  };
  find('.up-close').onclick = find('.up-cancel').onclick = () => dialog.close();
  dialog.onclose = () => {
    clearTimeout(timer);
    releasePreview();
    dialog.remove();
  };
  document.body.appendChild(dialog);
  dialog.showModal();
};
