const SEVERITY_COLORS = {
    safe:     { bg: '#000000', text: '#00cc66' },
    low:      { bg: '#0a1a0a', text: '#00cc66' },
    medium:   { bg: '#1a1200', text: '#ffbb33' },
    high:     { bg: '#2a0000', text: '#ff4444' },
    critical: { bg: '#550000', text: '#ffffff' }
};

const DIRECTION_TEXT = {
    left_rear:  '左后方来车',
    right_rear: '右后方来车',
    rear:       '正后方来车',
    left:       '左侧来车',
    right:      '右侧来车'
};

const DIRECTION_ARROW = {
    left_rear:  '↙',
    right_rear: '↘',
    rear:       '↓',
    left:       '←',
    right:      '→'
};

const OBJECT_TYPE_TEXT = {
    car: '小汽车',
    truck: '卡车',
    motorcycle: '摩托车',
    bicycle: '自行车',
    unknown: '车辆'
};

let eventCount = 0;

function updateHUD(alertData) {
    const colors = SEVERITY_COLORS[alertData.severity] || SEVERITY_COLORS.medium;
    const container = document.getElementById('hud-container');
    const arrowEl = document.getElementById('direction-arrow');
    const directionEl = document.getElementById('direction');
    const distanceEl = document.getElementById('distance');
    const objectEl = document.getElementById('object-type');
    const countEl = document.getElementById('event-count');

    container.style.backgroundColor = colors.bg;

    arrowEl.textContent = DIRECTION_ARROW[alertData.direction] || '';
    arrowEl.style.color = colors.text;

    directionEl.textContent = DIRECTION_TEXT[alertData.direction] || alertData.direction;
    directionEl.style.color = colors.text;

    distanceEl.textContent = alertData.distance.toFixed(1) + 'm';
    distanceEl.style.color = colors.text;

    objectEl.textContent = OBJECT_TYPE_TEXT[alertData.object_type] || '';

    eventCount++;
    countEl.textContent = eventCount;

    if (alertData.severity === 'critical') {
        container.classList.add('flash');
    } else {
        container.classList.remove('flash');
    }

    directionEl.classList.remove('pulse');
    void directionEl.offsetWidth;
    directionEl.classList.add('pulse');
}

function clearHUD() {
    const container = document.getElementById('hud-container');
    container.style.backgroundColor = '#000000';
    container.classList.remove('flash');
    document.getElementById('direction-arrow').textContent = '';
    document.getElementById('direction').textContent = '安全';
    document.getElementById('direction').style.color = '#00cc66';
    document.getElementById('distance').textContent = '';
    document.getElementById('object-type').textContent = '';
}

function resetEventCount() {
    eventCount = 0;
    document.getElementById('event-count').textContent = '0';
}
