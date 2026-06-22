const LEVELS = ['新手', '初级', '中级', '高级'];
const WOOD_TYPES = ['松木', '柏木', '榆木', '核桃木', '樱桃木', '其他'];

let woods = [];
let students = [];
let works = [];
let currentPromoteStudent = null;

function showMessage(text, type = 'error') {
    const msg = document.getElementById('msg');
    msg.textContent = text;
    msg.className = 'message ' + type;
    setTimeout(() => { msg.style.display = 'none'; }, 3000);
}

async function api(url, method = 'GET', data = null) {
    const options = { method, headers: { 'Content-Type': 'application/json' } };
    if (data) options.body = JSON.stringify(data);
    const res = await fetch(url, options);
    const json = await res.json();
    if (!res.ok) throw new Error(json.error || '请求失败');
    return json;
}

function switchTab(tabName) {
    document.querySelectorAll('.tab').forEach(t => t.classList.remove('active'));
    document.querySelectorAll('.panel').forEach(p => p.classList.remove('active'));
    document.querySelector(`.tab[data-tab="${tabName}"]`).classList.add('active');
    document.getElementById('panel-' + tabName).classList.add('active');
}

async function loadWoods() {
    try {
        woods = await api('/api/woods');
        renderWoodTable();
        renderWoodSelects();
    } catch (e) {
        showMessage('加载木料失败: ' + e.message);
    }
}

function renderWoodTable() {
    const tbody = document.querySelector('#wood-table tbody');
    if (woods.length === 0) {
        tbody.innerHTML = '<tr><td colspan="7" class="empty">暂无木料数据</td></tr>';
        return;
    }
    tbody.innerHTML = woods.map(w => `
        <tr>
            <td>${w.id}</td>
            <td>${w.name}</td>
            <td><span class="tag">${w.type}</span></td>
            <td style="color: ${w.quantity === 0 ? '#c62828' : '#3d2b1f'}; font-weight: ${w.quantity < 5 ? 'bold' : 'normal'}">${w.quantity}</td>
            <td>${w.unit}</td>
            <td>${w.price}</td>
            <td>
                <button class="small danger" onclick="deleteWood(${w.id})">删除</button>
            </td>
        </tr>
    `).join('');
}

function renderWoodSelects() {
    const studentSelects = [document.getElementById('work-student'), document.getElementById('stats-student')];
    const workWoodContainer = document.getElementById('wood-items');
}

async function addWood() {
    const name = document.getElementById('wood-name').value.trim();
    const type = document.getElementById('wood-type').value;
    const quantity = parseInt(document.getElementById('wood-quantity').value) || 0;
    const unit = document.getElementById('wood-unit').value;
    const price = parseInt(document.getElementById('wood-price').value) || 0;

    if (!name) { showMessage('请输入木料名称'); return; }

    try {
        await api('/api/woods', 'POST', { name, type, quantity, unit, price });
        showMessage('添加成功', 'success');
        document.getElementById('wood-name').value = '';
        document.getElementById('wood-quantity').value = '0';
        document.getElementById('wood-price').value = '0';
        loadWoods();
    } catch (e) {
        showMessage('添加失败: ' + e.message);
    }
}

async function deleteWood(id) {
    if (!confirm('确定要删除该木料吗？')) return;
    try {
        await api(`/api/woods/${id}`, 'DELETE');
        showMessage('删除成功', 'success');
        loadWoods();
    } catch (e) {
        showMessage('删除失败: ' + e.message);
    }
}

async function loadStudents() {
    try {
        students = await api('/api/students');
        renderStudentTable();
        renderStudentSelects();
    } catch (e) {
        showMessage('加载学员失败: ' + e.message);
    }
}

function renderStudentTable() {
    const tbody = document.querySelector('#student-table tbody');
    if (students.length === 0) {
        tbody.innerHTML = '<tr><td colspan="6" class="empty">暂无学员数据</td></tr>';
        return;
    }
    tbody.innerHTML = students.map(s => `
        <tr>
            <td>${s.id}</td>
            <td>${s.nickname}</td>
            <td>${s.phone || '-'}</td>
            <td><span class="tag">${s.direction}</span></td>
            <td><span class="tag" style="background: ${levelColor(s.level)}">${s.level}</span></td>
            <td>
                <button class="small secondary" onclick="openPromote(${s.id})">晋升</button>
                <button class="small danger" onclick="deleteStudent(${s.id})">删除</button>
            </td>
        </tr>
    `).join('');
}

function levelColor(level) {
    const colors = { '新手': '#ffccbc', '初级': '#ffe0b2', '中级': '#c5e1a5', '高级': '#81c784' };
    return colors[level] || '#d7ccc8';
}

function renderStudentSelects() {
    const sel1 = document.getElementById('work-student');
    const sel2 = document.getElementById('stats-student');
    const options = students.map(s => `<option value="${s.id}">${s.nickname} (${s.level})</option>`).join('');
    sel1.innerHTML = students.length ? options : '<option value="">暂无学员</option>';
    sel2.innerHTML = students.length ? options : '<option value="">暂无学员</option>';
}

async function addStudent() {
    const nickname = document.getElementById('student-nickname').value.trim();
    const phone = document.getElementById('student-phone').value.trim();
    const direction = document.getElementById('student-direction').value;
    const level = document.getElementById('student-level').value;

    if (!nickname) { showMessage('请输入学员昵称'); return; }

    try {
        await api('/api/students', 'POST', { nickname, phone, direction, level });
        showMessage('添加成功', 'success');
        document.getElementById('student-nickname').value = '';
        document.getElementById('student-phone').value = '';
        loadStudents();
    } catch (e) {
        showMessage('添加失败: ' + e.message);
    }
}

async function deleteStudent(id) {
    if (!confirm('确定要删除该学员吗？')) return;
    try {
        await api(`/api/students/${id}`, 'DELETE');
        showMessage('删除成功', 'success');
        loadStudents();
    } catch (e) {
        showMessage('删除失败: ' + e.message);
    }
}

function openPromote(studentId) {
    const student = students.find(s => s.id === studentId);
    if (!student) return;
    currentPromoteStudent = student;

    document.getElementById('promote-info').innerHTML = `
        <p><strong>${student.nickname}</strong> 当前等级：<span class="tag">${student.level}</span></p>
    `;

    const currentIdx = LEVELS.indexOf(student.level);
    const nextLevels = LEVELS.slice(currentIdx + 1);
    const sel = document.getElementById('promote-level');
    if (nextLevels.length === 0) {
        sel.innerHTML = '<option value="">已达最高等级</option>';
    } else {
        sel.innerHTML = nextLevels.map(l => `<option value="${l}">${l}</option>`).join('');
    }

    document.getElementById('promote-modal').classList.add('active');
}

function closePromote() {
    document.getElementById('promote-modal').classList.remove('active');
    currentPromoteStudent = null;
}

async function confirmPromote() {
    if (!currentPromoteStudent) return;
    const newLevel = document.getElementById('promote-level').value;
    if (!newLevel) { showMessage('已达最高等级，无法晋升'); return; }

    try {
        await api(`/api/students/${currentPromoteStudent.id}/promote`, 'POST', { new_level: newLevel });
        showMessage('晋升成功', 'success');
        closePromote();
        loadStudents();
    } catch (e) {
        showMessage('晋升失败: ' + e.message);
    }
}

function addWoodItem() {
    const container = document.getElementById('wood-items');
    const item = document.createElement('div');
    item.className = 'wood-item';
    const options = woods.map(w => `<option value="${w.id}">${w.name} (库存: ${w.quantity}${w.unit})</option>`).join('');
    item.innerHTML = `
        <select class="wood-select">${woods.length ? options : '<option value="">暂无木料</option>'}</select>
        <input type="number" class="wood-qty" min="1" value="1" style="width: 80px;" placeholder="用量">
        <button class="small danger" onclick="this.parentElement.remove()">移除</button>
    `;
    container.appendChild(item);
}

async function loadWorks() {
    try {
        works = await api('/api/works');
        renderWorkTable();
    } catch (e) {
        showMessage('加载作品失败: ' + e.message);
    }
}

function renderWorkTable() {
    const tbody = document.querySelector('#work-table tbody');
    if (works.length === 0) {
        tbody.innerHTML = '<tr><td colspan="5" class="empty">暂无作品数据</td></tr>';
        return;
    }
    tbody.innerHTML = works.map(w => `
        <tr>
            <td>${w.id}</td>
            <td>${w.student_name}</td>
            <td>${w.name}</td>
            <td>${w.finish_date}</td>
            <td>${w.woods.map(ww => `${ww.wood_name} × ${ww.quantity}${ww.wood_unit}`).join('、')}</td>
        </tr>
    `).join('');
}

async function addWork() {
    const studentId = parseInt(document.getElementById('work-student').value);
    const name = document.getElementById('work-name').value.trim();
    const finishDate = document.getElementById('work-date').value;

    if (!studentId) { showMessage('请选择学员'); return; }
    if (!name) { showMessage('请输入作品名'); return; }
    if (!finishDate) { showMessage('请选择完成日期'); return; }

    const woodItems = document.querySelectorAll('.wood-item');
    const woodList = [];
    for (const item of woodItems) {
        const woodId = parseInt(item.querySelector('.wood-select').value);
        const qty = parseInt(item.querySelector('.wood-qty').value);
        if (woodId && qty > 0) {
            woodList.push({ wood_id: woodId, quantity: qty });
        }
    }

    if (woodList.length === 0) { showMessage('请至少添加一种木料'); return; }

    try {
        await api('/api/works', 'POST', {
            student_id: studentId,
            name,
            finish_date: finishDate,
            woods: woodList
        });
        showMessage('登记成功', 'success');
        document.getElementById('work-name').value = '';
        document.getElementById('wood-items').innerHTML = '';
        loadWorks();
        loadWoods();
    } catch (e) {
        let msg = '登记失败: ' + e.message;
        try {
            const res = await fetch('/api/works', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ student_id: studentId, name, finish_date: finishDate, woods: woodList })
            });
            const json = await res.json();
            if (json.shortage) {
                msg = '木料库存不足：' + json.shortage.map(s => `${s.name} (需${s.needed}${s.unit}，缺${s.needed - s.available}${s.unit})`).join('、');
            }
        } catch (e2) {}
        showMessage(msg);
    }
}

async function loadMonthlyStats() {
    try {
        const data = await api('/api/stats/monthly-wood-consumption');
        const container = document.getElementById('monthly-stats');
        if (data.stats.length === 0) {
            container.innerHTML = '<p class="empty">本月暂无消耗数据</p>';
            return;
        }
        container.innerHTML = data.stats.map(s => `
            <div class="stat-card">
                <div class="type">${s.wood_type}</div>
                <div class="num">${s.total_quantity}</div>
            </div>
        `).join('');
    } catch (e) {
        showMessage('加载统计失败: ' + e.message);
    }
}

async function queryStudentStats() {
    const studentId = document.getElementById('stats-student').value;
    if (!studentId) { showMessage('请选择学员'); return; }

    try {
        const [worksData, consumptionData] = await Promise.all([
            api(`/api/students/${studentId}/works`),
            api(`/api/students/${studentId}/wood-consumption`)
        ]);

        const detailDiv = document.getElementById('student-detail');
        detailDiv.style.display = 'block';
        detailDiv.innerHTML = `
            <p><strong>${worksData.student.nickname}</strong> · 等级：<span class="tag">${worksData.student.level}</span> · 作品数：${worksData.works.length}件</p>
        `;

        const worksDiv = document.getElementById('student-works');
        worksDiv.style.display = 'block';
        const worksTbody = document.querySelector('#student-work-table tbody');
        if (worksData.works.length === 0) {
            worksTbody.innerHTML = '<tr><td colspan="3" class="empty">暂无作品</td></tr>';
        } else {
            worksTbody.innerHTML = worksData.works.map(w => `
                <tr>
                    <td>${w.name}</td>
                    <td>${w.finish_date}</td>
                    <td>${w.woods.map(ww => `${ww.wood_name} × ${ww.quantity}${ww.wood_unit}`).join('、')}</td>
                </tr>
            `).join('');
        }

        const consDiv = document.getElementById('student-consumption');
        consDiv.style.display = 'block';
        const consTbody = document.querySelector('#student-consumption-table tbody');
        if (consumptionData.consumption.length === 0) {
            consTbody.innerHTML = '<tr><td colspan="2" class="empty">暂无消耗记录</td></tr>';
        } else {
            consTbody.innerHTML = consumptionData.consumption.map(c => `
                <tr>
                    <td>${c.name}</td>
                    <td>${c.total_quantity} ${c.unit}</td>
                </tr>
            `).join('');
        }
    } catch (e) {
        showMessage('查询失败: ' + e.message);
    }
}

function init() {
    const today = new Date().toISOString().split('T')[0];
    document.getElementById('work-date').value = today;

    document.querySelectorAll('.tab').forEach(tab => {
        tab.addEventListener('click', () => switchTab(tab.dataset.tab));
    });

    document.getElementById('add-wood-btn').addEventListener('click', addWood);
    document.getElementById('add-student-btn').addEventListener('click', addStudent);
    document.getElementById('add-wood-item-btn').addEventListener('click', addWoodItem);
    document.getElementById('add-work-btn').addEventListener('click', addWork);
    document.getElementById('promote-cancel').addEventListener('click', closePromote);
    document.getElementById('promote-confirm').addEventListener('click', confirmPromote);
    document.getElementById('query-student-btn').addEventListener('click', queryStudentStats);

    loadWoods();
    loadStudents();
    loadWorks();
    loadMonthlyStats();
}

document.addEventListener('DOMContentLoaded', init);
