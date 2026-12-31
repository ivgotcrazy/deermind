window.nbSheets = [
  [
    { stem: '一桶油取出 24 升，还剩原来的 2/5。这桶油原来有多少升？' },
    { stem: '小林读了 36 页，正好读了全书的 3/5。这本书有多少页？' },
    { stem: '看图，学校花坛一共有多少盆花？', diagram: 'strip' },
    {
      stem: '果园里有 48 棵桃树，占果树总数的 3/8，其余都是梨树。',
      parts: ['果园里一共有多少棵果树？', '梨树有多少棵？', '梨树占果树总数的几分之几？']
    },
    { stem: '一辆汽车行驶了 72 千米，还剩全程的 1/4。全程有多少千米？' }
  ],
  [
    { kind: 'single', stem: '哪道算式的商比 6 大？', opts: ['6 ÷ 3/2', '6 ÷ 3/4', '6 ÷ 1', '6 ÷ 2'] },
    { kind: 'judge', stem: '判断对错：把 3/4 千克糖平均分成 3 份，每份重 1/4 千克。' },
    { kind: 'blank', stem: '填一填：3/5 ÷ 2 = ＿，2 ÷ 1/4 = ＿。' },
    { kind: 'mixed', stem: '一根绳子用去 12 米，还剩全长的 1/4。求原来有多长，该选哪个算式？请说明理由。', opts: ['12 ÷ 1/4', '12 ÷ (1 − 1/4)'] },
    { scope: 'pending', stem: '地图上 3/4 厘米表示实际距离 6 千米。图上 1 厘米表示多少千米？' },
    { scope: 'out', stem: '一个圆的半径是 4 厘米，求它的面积。' }
  ]
].map(sheet => sheet.map(q => ({ kind: 'free', scope: 'in', parts: [], diagram: '', ...q })));

window.openUpload = function openUpload(onConfirm, isCollected, isPending = () => false, courseName = '', courseStatus = q => q.scope) {
  const { nbIcon: icon, nbMath: math, nbDiagram: diagram } = window;
  const labels = { free: '解答题', mixed: '解答题 · 选择并说明', single: '选择题 · 单选', judge: '判断题', blank: '填空题' };
  const letter = i => String.fromCharCode(65 + i);
  const pages = structuredClone(window.nbSheets).map((items, page) => ({
    items: page ? items : items.slice(0, 4), selected: new Set(), sent: new Set()
  }));
  let current, sheet, candidates, selected, sent, rows, box;
  const dialog = document.createElement('dialog');
  dialog.id = 'nb-upload';
  dialog.setAttribute('aria-labelledby', 'up-title');
  const find = selector => dialog.querySelector(selector);
  const all = selector => [...dialog.querySelectorAll(selector)];
  const question = item => math(item.stem) + item.parts.map((part, i) =>
    `<span class="up-part">（${i + 1}）${math(part)}</span>`).join('') +
    (item.opts ? `<span class="up-options">${item.opts.map((value, i) =>
      `<span>${letter(i)}. ${math(value)}</span>`).join('')}</span>` : '');
  let preview = '';
  let supplemented = false;
  let cropIndex;
  let timer;

  dialog.innerHTML = `
    <div class="up-heading">
      <h2 id="up-title" tabindex="-1">拍照或上传</h2>
      <div class="up-switch" role="group" aria-label="切换示例照片" hidden>
        <button data-page="0">应用题练习</button><button data-page="1">题型与范围</button>
      </div>
      <button class="up-close" aria-label="关闭">${icon('close', 22)}</button>
    </div>
    <div class="up-picker">
      <div class="up-drop">
        <div class="up-art">${icon('image', 41)}</div>
        <strong>一张照片可以拍多道题</strong>
        <span class="up-course"></span>
        <span>拍全题干、小问和配图，记得裁去姓名和学校。</span>
        <img class="up-preview" hidden alt="本机照片预览">
        <div class="up-actions">
          <button class="btn primary" data-photo="camera">${icon('camera')}拍照</button>
          <button class="btn" data-photo="file">${icon('image')}选择图片</button>
        </div>
      </div>
      <p class="up-note" role="status">照片仅在本机预览，试试用示例照片收录题目。</p>
      <div class="up-example">
        <button class="up-link" data-page="0">${icon('image', 19)}使用示例照片<span>多道题、补图、框选</span></button>
        <button class="up-link" data-page="1">${icon('test', 19)}题型与范围<span>四种题型、待审核题</span></button>
      </div>
    </div>
    <div class="up-compare" hidden>
      <div class="up-original">
        <div class="up-bar"><strong>原图 · 示例照片</strong>
          <button class="up-link up-crop">${icon('crop', 17)}框选补识别</button>
        </div>
        <div class="up-photo">
          <div class="up-paper"></div>
          <div class="up-extra" hidden><strong>第 3 题补图</strong>${diagram()}</div>
        </div>
        <div class="up-crop-tools" hidden>
          <span role="status"></span>
          <button class="btn primary" disabled>重新识别</button>
        </div>
      </div>
      <div class="up-results">
        <div class="up-bar"><strong role="status"></strong><span>核对后勾选整道题</span></div>
        <div class="up-list"></div>
      </div>
    </div>
    <div class="up-footer" hidden>
      <div role="status"><p class="up-count"></p><p class="up-info"></p></div>
      <button class="btn up-cancel">取消</button>
      <button class="btn primary up-submit" disabled>确认收录</button>
    </div>
    <input type="file" accept="image/*" hidden>`;
  find('.up-course').textContent = courseName;
  const input = find('[type=file]');
  const paper = find('.up-paper');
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
      const note = source === 'extra' ? area.querySelector('[role=status]') : find('.up-note');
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
    const awaiting = [...selected].filter(i => candidates[i].scope === 'pending').length;
    const footer = find('.up-footer');
    const done = pages.some(p => p.sent.size);
    const editing = !!find('.up-editor');
    const loading = !list.children.length;
    const blocked = editing || loading || !cropTools.hidden;
    const count = find('.up-count');
    const completed = !selected.size && sent.size > 0;
    count.textContent = completed ? current.receipt
      : '已选 ' + selected.size + ' 题' + (awaiting ? '，其中 ' + awaiting + ' 题需审核' : '');
    const review = completed ? current.submittedForReview : awaiting;
    find('.up-info').textContent = review ? '审核通过后自动收录，可在「收录进度」查看。'
      : completed ? '已保存，还可以继续核对其他题。' : '只保存题目和必要配图，不收录作答。';
    footer.classList.toggle('up-done', completed);
    submit.disabled = !selected.size || blocked;
    submit.hidden = completed;
    submit.textContent = awaiting === selected.size && awaiting ? '提交审核' : '确认收录';
    const cancel = find('.up-cancel');
    cancel.classList.toggle('primary', submit.hidden);
    cancel.textContent = done ? '完成' : '取消';
    find('.up-crop').disabled = editing || loading;
    all('.up-switch button').forEach(button => button.disabled = blocked);
  }

  function showItem(index, focus = false) {
    const item = candidates[index];
    item.scope=courseStatus(item);
    const retired=item.scope==='retired';
    const missing = item.diagram && !supplemented;
    const pending = !missing && (isPending(item) || (sent.has(index) && item.scope === 'pending'));
    const duplicate = !missing && isCollected(item);
    const outside = item.scope === 'out';
    const locked = sent.has(index) || pending;
    const disabled = missing || locked || outside || retired;
    if (disabled) selected.delete(index);
    const row = list.children[index] || list.appendChild(document.createElement('div'));
    const number = '第 ' + (index + 1) + ' 题';
    const status = pending ? '已提交审核' : locked ? '已收录' : duplicate ? '已在本中' : '';
    const note = missing ? '笔迹挡住了线段图，请补图。'
      : retired ? '这道题已停用，暂时不能添加。'
      : outside ? '这道圆的面积题不在本课范围内，暂不收录。'
      : pending ? '请到「收录进度」查看审核结果。'
      : !locked && item.scope === 'pending' ? '需审核是否属于本课。通过后自动收录。' : '';
    row.className = 'up-item';
    row.innerHTML = `
      <label><input type="checkbox" aria-label="收录${number}" ${disabled ? 'disabled' : ''}
        ${selected.has(index) ? 'checked' : ''}>
        <span>
          <span class="up-kind"><strong>${number}</strong>${labels[item.kind]}
          ${status ? `<span class="up-existing">${status}</span>` : ''}</span>
          <span class="up-text">${question(item)}</span>
          ${item.diagram && !missing ? diagram() : ''}
        </span>
      </label>
      ${locked ? '' : `<button class="up-link up-edit" aria-label="更正${number}">${icon('edit', 15)}更正</button>`}
      ${note ? `<div class="up-warning ${outside || pending ? 'up-muted' : ''}">
        <span>${note}</span>
        ${missing ? `<button class="up-link">${icon('plus', 16)}补图</button>` : ''}
      </div>` : ''}`;
    const check = row.querySelector('input');
    check.onchange = () => {
      if (check.checked) selected.add(index);
      else selected.delete(index);
      updateSelection();
    };
    if (!locked) row.querySelector('.up-edit').onclick = () => editItem(row, index);
    if (missing) row.querySelector('.up-warning button').onclick = () => supplement(row, index);
    if (focus) {
      row.scrollIntoView({ block: 'nearest' });
      (check.disabled ? find('#up-title') : check).focus({ preventScroll: true });
    }
    updateSelection();
  }

  function editItem(row, index) {
    if (!cropTools.hidden) toggleCrop();
    const item = candidates[index];
    const fields = [item.stem, ...item.parts, ...(item.opts || [])];
    const name = i => i === 0 ? '题干' : i <= item.parts.length ? '小问 ' + i : '选项 ' + letter(i - item.parts.length - 1);
    row.innerHTML = `<form class="up-editor">
      <strong>更正第 ${index + 1} 题</strong>
      ${fields.map((_, i) => `<label>${name(i)}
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
      const [stem, ...rest] = textareas.map(field => field.value.trim());
      if (item.kind === 'blank' && (stem.match(/[＿_]+/g) || []).length !== 2) {
        textareas[0].setCustomValidity('请保留题目里的两个空位。');
        textareas[0].reportValidity();
        return;
      }
      const original = sheet[index];
      const updated = { ...original, stem: item.kind === 'blank' ? stem.replace(/[＿_]+/g,'＿') : stem, parts: rest.slice(0, item.parts.length) };
      if (item.opts) updated.opts = rest.slice(item.parts.length);
      // 示例不能重新判断课程归属。改动题意后交由审核，不套用原有解答。
      if (question(updated) !== question(original)) {
        updated.edited = true;
        updated.scope = 'pending';
        selected.delete(index);
      }
      candidates[index] = updated;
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
    updateSelection();
  }

  paper.onkeydown = event => {
    if (cropTools.hidden || !['Enter', ' '].includes(event.key)) return;
    const index = rows.indexOf(event.target);
    if (index < 0) return;
    event.preventDefault();
    cropTarget(index);
    cropTools.querySelector('button').focus();
  };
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
    if (!candidates[index]) candidates[index] = structuredClone(sheet[index]);
    find('.up-results strong').textContent = `识别出 ${candidates.length} 题`;
    showItem(index, true);
  };

  all('[data-photo]').forEach(button => button.onclick = () => choosePhoto(button.dataset.photo));
  function showPage(index) {
    if (sheet === window.nbSheets[index]) return;
    releasePreview();
    sheet = window.nbSheets[index];
    current = pages[index];
    ({ items: candidates, selected, sent } = current);
    find('.up-picker').hidden = true;
    find('.up-compare').hidden = find('.up-footer').hidden = find('.up-switch').hidden = false;
    dialog.classList.add('up-wide');
    find('#up-title').textContent = '核对题目';
    find('#up-title').focus();
    all('.up-switch button').forEach((button, i) => button.setAttribute('aria-pressed', String(i === index)));
    find('.up-original strong').textContent = '示例照片 ' + (index + 1);
    paper.innerHTML = `
            <div class="up-sheet-heading">${index ? '数学综合练习' : '分数除法练习'}</div>
            ${sheet.map((item, i) => `
              <div class="up-print">
                <b>${i + 1}.</b><span>${question(item)}</span>
                ${item.diagram ? `<div class="up-covered">${diagram()}
                  <svg viewBox="0 0 250 60" aria-hidden="true">
                    <path d="M8 21Q167 -1 31 26T96 20T67 32T121 22M15 30L125 9L32 32L195 14L72 28L226 16M98 37L223 29L175 29"/>
                  </svg></div>` : ''}
              </div>`).join('')}
            <div class="up-box" hidden></div>`;
    rows = all('.up-print');
    box = find('.up-box');
    find('.up-extra').hidden = index !== 0 || !supplemented;
    find('.up-photo').scrollTop = 0;
    list.replaceChildren();
    find('.up-results strong').textContent = '正在识别示例照片…';
    updateSelection();
    timer = setTimeout(() => {
      find('.up-results strong').textContent = `识别出 ${candidates.length} 题`;
      candidates.forEach((_, i) => showItem(i));
    }, 300);
  }
  all('[data-page]').forEach(button => button.onclick = () => showPage(Number(button.dataset.page)));
  submit.onclick = () => {
    if (!dialog.open || submit.disabled) return;
    const indices = [...selected];
    const batch = indices.map(i => candidates[i]);
    submit.disabled = true;
    const { added, existing, pending } = onConfirm(batch);
    current.receipt = [
      added && `新增 ${added} 道`, existing && `已有 ${existing} 道`, pending && `待审核 ${pending} 道`
    ].filter(Boolean).join('，');
    current.submittedForReview = pending;
    indices.forEach(i => sent.add(i));
    selected.clear();
    indices.forEach(i => showItem(i));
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
