
(function(){
  const primary = getComputedStyle(document.documentElement).getPropertyValue('--primary').trim() || '#5D87FF';
  const cyan = getComputedStyle(document.documentElement).getPropertyValue('--cyan').trim() || '#49BEFF';

  const earningOptions = {
    chart: { type: 'bar', height: 250, toolbar: { show:false }, foreColor: '#94A3B8' },
    series: [{ name:'Earnings', data: (typeof eVals!=='undefined') ? eVals : [12,18,14,20,22,26,23] }],
    xaxis: { categories: (typeof eLabels!=='undefined') ? eLabels : ['M','T','W','T','F','S','S'] },
    colors: [primary],
    plotOptions: { bar: { borderRadius: 6, columnWidth: '40%' } },
    grid: { borderColor: 'rgba(255,255,255,0.06)' },
  };
  const earningEl = document.querySelector('#earningChart');
  if(earningEl){ new ApexCharts(earningEl, earningOptions).render(); }

  const orderOptions = {
    chart: { type: 'area', height: 250, toolbar: { show:false }, foreColor: '#94A3B8' },
    series: [{ name:'Orders', data: (typeof oVals!=='undefined') ? oVals : [5,12,8,15,18,25,30] }],
    colors: [cyan],
    stroke: { curve: 'smooth', width: 3 },
    fill: { type: 'gradient', gradient: { shadeIntensity: 0.5, opacityFrom: 0.25, opacityTo: 0.05 } },
    xaxis: { categories: (typeof oLabels!=='undefined') ? oLabels : ['M','T','W','T','F','S','S'] },
    grid: { borderColor: 'rgba(255,255,255,0.06)' },
  };
  const ordersEl = document.querySelector('#ordersChart');
  if(ordersEl){ new ApexCharts(ordersEl, orderOptions).render(); }

  const profitOptions = {
    chart: { type: 'donut', height: 260, foreColor: '#94A3B8' },
    series: (typeof profitVals!=='undefined') ? profitVals : [300,600,100],
    labels: ['Profit','Cost','Fees'],
    colors: [primary, '#64748b', cyan],
    dataLabels: { enabled: false },
    legend: { position: 'bottom' },
    plotOptions: { pie: { donut: { size: '68%' } } }
  };
  const profitEl = document.querySelector('#profitChart');
  if(profitEl){ new ApexCharts(profitEl, profitOptions).render(); }

  const customersOptions = {
    chart: { type:'line', height: 260, toolbar: { show:false }, sparkline:{enabled:false}, foreColor: '#94A3B8' },
    series: [{ name:'Active Customers', data: (typeof cVals!=='undefined') ? cVals : [1,2,1,3,2,2,3] }],
    colors: [primary],
    stroke: { curve:'smooth', width:3 },
    xaxis: { categories: (typeof cLabels!=='undefined') ? cLabels : ['M','T','W','T','F','S','S'] },
    grid: { borderColor: 'rgba(255,255,255,0.06)' },
  };
  const customersEl = document.querySelector('#customersChart');
  if(customersEl){ new ApexCharts(customersEl, customersOptions).render(); }

})();
