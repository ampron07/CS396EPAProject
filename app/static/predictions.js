(() => {
  const node = document.getElementById('prediction-data');
  if (!node) return;
  const data = JSON.parse(node.textContent);
  if (typeof Chart === 'undefined') {
    document.querySelectorAll('.prediction-chart-wrap').forEach(el => {
      el.textContent = 'Charts require Chart.js to load. Check your internet connection.';
    });
    return;
  }
  const observed = data.historical;
  const future = data.forecast;
  const holdout = data.holdout;
  const format = n => Number(n).toLocaleString(undefined, {maximumFractionDigits: 2});
  const options = (title) => ({
    responsive: true, maintainAspectRatio: false,
    interaction: {mode: 'index', intersect: false},
    plugins: {legend: {position: 'bottom'}, title: {display: false, text: title}},
    scales: {y: {beginAtZero: true, title: {display: true, text: 'CO₂ short tons/day'}},
             x: {ticks: {maxTicksLimit: 9, maxRotation: 0}}}
  });
  new Chart(document.getElementById('forecast-chart'), {
    type: 'line', data: {
      labels: [...observed.map(x => x.date), ...future.map(x => x.date)],
      datasets: [
        {label: 'Observed', data: [...observed.map(x => x.co2), ...future.map(() => null)],
         borderColor: '#2877a6', backgroundColor: '#2877a6', pointRadius: 0, tension: 0.15},
        {label: 'Linear regression', data: [...observed.slice(0, -1).map(() => null), observed.at(-1).co2, ...future.map(x => x.co2)],
         borderColor: '#d97706', borderDash: [6, 4], pointRadius: 0, tension: 0.15},
        {label: 'Ridge regression', data: [...observed.slice(0, -1).map(() => null), observed.at(-1).co2, ...future.map(x => x.ridge_co2)],
         borderColor: '#8b5cf6', borderDash: [8, 3], pointRadius: 0, tension: 0.15},
        {label: '7-day seasonal baseline', data: [...observed.map(() => null), ...future.map(x => x.seasonal_co2)],
         borderColor: '#1b8b69', borderDash: [3, 3], pointRadius: 0, tension: 0.15}
      ]
    }, options: options('Forecast')
  });
  new Chart(document.getElementById('validation-chart'), {
    type: 'line', data: {labels: holdout.map(x => x.date), datasets: [
      {label: 'Actual', data: holdout.map(x => x.actual), borderColor: '#2877a6', pointRadius: 1},
      {label: 'Linear regression', data: holdout.map(x => x.predicted), borderColor: '#d97706', borderDash: [6, 4], pointRadius: 1},
      {label: 'Ridge regression', data: holdout.map(x => x.ridge_predicted), borderColor: '#8b5cf6', borderDash: [8, 3], pointRadius: 1},
      {label: '7-day seasonal baseline', data: holdout.map(x => x.seasonal_predicted), borderColor: '#1b8b69', borderDash: [3, 3], pointRadius: 1}
    ]}, options: options('Validation')
  });
  new Chart(document.getElementById('accuracy-chart'), {
    type: 'bar',
    data: {labels: ['Linear regression', 'Ridge regression', '7-day seasonal baseline'], datasets: [
      {label: 'MAE (short tons/day)', data: [data.mae, data.ridge_mae, data.seasonal_mae], backgroundColor: ['#d97706', '#8b5cf6', '#1b8b69']}
    ]},
    options: {...options('Accuracy comparison'), scales: {y: {beginAtZero: true, title: {display: true, text: 'Mean absolute error (short tons/day)'}}, x: {}}}
  });
})();

(() => {
  const node = document.getElementById('sensitivity-data');
  if (!node) return;
  if (typeof Chart === 'undefined') return;
  const info = JSON.parse(node.textContent);
  const fieldSelect = document.getElementById('sensitivity-variable');
  const percentSlider = document.getElementById('sensitivity-percent');
  const format = n => Number(n).toLocaleString(undefined, {maximumFractionDigits: 2});
  const signed = n => `${n > 0 ? '+' : ''}${format(n)}`;
  const chosen = () => info.curves[fieldSelect.value].find(p => p.percent === Number(percentSlider.value));
  const options = (yLabel) => ({
    responsive: true, maintainAspectRatio: false,
    interaction: {mode: 'nearest', intersect: false},
    plugins: {legend: {position: 'bottom'}, tooltip: {callbacks: {label: context => {
      const raw = context.raw;
      return `${context.dataset.label}: ${format(raw.y ?? raw)} CO₂ short tons/day`;
    }}}},
    scales: {x: {title: {display: true, text: ''}}, y: {beginAtZero: true, title: {display: true, text: yLabel}}}
  });
  const curve = new Chart(document.getElementById('sensitivity-curve'), {
    type: 'scatter', data: {datasets: []}, options: {
      ...options('Predicted CO₂ (short tons/day)'),
      scales: {x: {type: 'linear', title: {display: true, text: ''}},
               y: {beginAtZero: true, title: {display: true, text: 'Predicted CO₂ (short tons/day)'}}}
    }
  });
  const bar = new Chart(document.getElementById('sensitivity-scenarios'), {
    type: 'bar', data: {labels: [], datasets: []},
    options: options('Predicted CO₂ (short tons/day)')
  });
  const base = info.baseline_prediction;
  const warning = document.getElementById('sensitivity-warning');
  const redraw = () => {
    const field = fieldSelect.value;
    const meta = info.fields[field];
    const pts = info.curves[field];
    const selected = chosen();
    const baselineInput = info.baseline_inputs[field];
    const range = info.ranges[field];
    document.getElementById('sensitivity-percent-label').textContent = `${selected.percent > 0 ? '+' : ''}${selected.percent}%`;
    document.getElementById('sensitivity-baseline').textContent = format(base);
    document.getElementById('sensitivity-estimate').textContent = format(selected.prediction);
    document.getElementById('sensitivity-difference').textContent = signed(selected.difference);
    document.getElementById('sensitivity-difference-pct').textContent = selected.difference_pct === null ? 'Undefined (zero baseline)' : `${signed(selected.difference_pct)}%`;
    document.getElementById('sensitivity-operating-values').textContent =
      `${meta.label}: baseline ${format(baselineInput)} ${meta.unit}; scenario ${format(selected.input)} ${meta.unit}. Observed range: ${format(range[0])}–${format(range[1])} ${meta.unit}.`;
    warning.hidden = !selected.out_of_range;
    warning.textContent = selected.out_of_range ? 'Warning: Selected value is outside the observed training-data input range. Extrapolations are less reliable.' : '';
    const inRange = pts.filter(p => !p.out_of_range).map(p => ({x: p.input, y: p.prediction}));
    const outside = pts.filter(p => p.out_of_range).map(p => ({x: p.input, y: p.prediction}));
    curve.data.datasets = [
      {label: 'Sensitivity curve', type: 'line', data: pts.map(p => ({x:p.input,y:p.prediction})), borderColor: '#245b82', pointRadius: 0, fill: false},
      {label: 'Inside observed input range', data: inRange, pointBackgroundColor: '#245b82', pointRadius: 4},
      {label: 'Outside observed input range', data: outside, pointBackgroundColor: '#d97706', pointRadius: 5},
      {label: 'Baseline point', data: [{x:baselineInput,y:base}], pointBackgroundColor: '#0f766e', pointRadius: 7},
      {label: 'Baseline reference · horizontal', type: 'line', data: [{x:Math.min(...pts.map(p=>p.input)),y:base},{x:Math.max(...pts.map(p=>p.input)),y:base}], borderColor:'#0f766e', borderDash:[5,5], pointRadius:0},
      {label: 'Baseline reference · vertical', type: 'line', data: [{x:baselineInput,y:0},{x:baselineInput,y:Math.max(...pts.map(p=>p.prediction),base)*1.08}], borderColor:'#0f766e', borderDash:[5,5], pointRadius:0},
      {label: 'Selected scenario', data: [{x:selected.input,y:selected.prediction}], pointBackgroundColor:'#b45309', pointRadius:7}
    ];
    curve.options.scales.x.title.text = `${meta.label} (${meta.unit})`;
    curve.update();
    const named = [pts.find(p=>p.percent===0), pts.find(p=>p.percent===-10),pts.find(p=>p.percent===10),selected];
    bar.data.labels = ['Baseline','−10%','+10%',`Custom ${selected.percent>0?'+':''}${selected.percent}%`];
    bar.data.datasets = [{label:'CO₂ short tons/day', data:named.map(p=>p.prediction), backgroundColor:named.map(p=>p.out_of_range?'#d97706':'#245b82')}];
    bar.options.plugins.tooltip.callbacks.afterLabel = ctx => {
      const p = named[ctx.dataIndex];
      return [`Input: ${format(p.input)} ${meta.unit}`, `Change: ${signed(p.difference)} tons/day`, `Percent: ${p.difference_pct === null ? 'undefined' : signed(p.difference_pct)+'%'}`, p.out_of_range?'Outside observed range':'Within observed range'];
    };
    bar.update();
  };
  fieldSelect.addEventListener('change',redraw);
  percentSlider.addEventListener('input',redraw);
  document.getElementById('sensitivity-export').addEventListener('click', () => {
    const field=fieldSelect.value, selected=chosen();
    const quoted = v => `"${String(v??'').replaceAll('"','""')}"`;
    const header=['model','facility input','scenario','input value','input unit','co2 short tons per day','absolute change','percent change','outside observed range','validation MAE','training dates','test dates'];
    const rows=[info.curves[field].find(p=>p.percent===0),info.curves[field].find(p=>p.percent===-10),info.curves[field].find(p=>p.percent===10),selected];
    const csv=[header, ...rows.map(p=>[info.model,field,p.name,p.input,info.fields[field].unit,p.prediction,p.difference,p.difference_pct,p.out_of_range,info.mae,`${info.training_start} to ${info.training_end}`,`${info.test_start} to ${info.test_end}`])].map(row=>row.map(quoted).join(',')).join('\r\n');
    const url=URL.createObjectURL(new Blob([csv],{type:'text/csv;charset=utf-8;'}));
    const a=document.createElement('a');a.href=url;a.download=`epa_sensitivity_${field}.csv`;a.click();URL.revokeObjectURL(url);
  });
  document.getElementById('sensitivity-image').addEventListener('click', () => {
    const a=document.createElement('a');a.href=curve.toBase64Image();a.download=`epa_sensitivity_${fieldSelect.value}.png`;a.click();
  });
  redraw();
})();
