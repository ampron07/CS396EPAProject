document.addEventListener('DOMContentLoaded', () => {
  const mount = document.getElementById('impact-chart');
  const dataset = document.getElementById('impact-chart-data');
  if (!mount || !dataset) return;
  const rows = JSON.parse(dataset.textContent);
  if (typeof Plotly === 'undefined') {
    mount.textContent = 'Interactive chart unavailable. Use the table or CSV export to view results.';
    return;
  }
  const labels = rows.map(x => x.facility).reverse();
  const values = rows.map(x => x.value).reverse();
  Plotly.newPlot(mount, [{type:'bar', orientation:'h', x:values, y:labels,
    marker:{color:'#1b827b'}, hovertemplate:'%{y}<br>%{x:,.4g}<extra></extra>'}],
    {margin:{l:185,r:25,t:20,b:70}, xaxis:{title:'Potential impact (selected category unit)'},
     yaxis:{automargin:true}, paper_bgcolor:'rgba(0,0,0,0)', plot_bgcolor:'rgba(0,0,0,0)'},
    {responsive:true, displaylogo:false, toImageButtonOptions:{format:'png',filename:'traci_impact_assessment'}});
});
