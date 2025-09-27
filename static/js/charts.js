// ==========================
//  Earning Chart
// ==========================
var optionsEarning = {
  chart: {
    type: 'area',
    height: 200,
    toolbar: { show: false },
    sparkline: { enabled: true }
  },
  stroke: {
    curve: 'smooth',
    width: 2
  },
  fill: {
    type: "gradient",
    gradient: {
      shadeIntensity: 1,
      opacityFrom: 0.4,
      opacityTo: 0,
      stops: [0, 90, 100]
    }
  },
  series: [{
    name: 'Earning',
    data: eVals
  }],
  xaxis: {
    categories: eLabels
  },
  colors: ['#5D87FF']
};
new ApexCharts(document.querySelector("#earningChart"), optionsEarning).render();


// ==========================
//  Orders Chart
// ==========================
var optionsOrders = {
  chart: {
    type: 'bar',
    height: 200,
    toolbar: { show: false },
    sparkline: { enabled: true }
  },
  plotOptions: {
    bar: {
      columnWidth: '45%',
      borderRadius: 4
    }
  },
  series: [{
    name: 'Orders',
    data: oVals
  }],
  xaxis: {
    categories: oLabels
  },
  colors: ['#49BEFF']
};
new ApexCharts(document.querySelector("#ordersChart"), optionsOrders).render();


// ==========================
//  Profit Chart
// ==========================
var optionsProfit = {
  chart: {
    type: 'line',
    height: 200,
    toolbar: { show: false },
    sparkline: { enabled: true }
  },
  stroke: {
    curve: 'smooth',
    width: 3
  },
  markers: {
    size: 4
  },
  series: [{
    name: 'Profit',
    data: profitVals
  }],
  xaxis: {
    categories: eLabels
  },
  colors: ['#E9B949']
};
new ApexCharts(document.querySelector("#profitChart"), optionsProfit).render();


// ==========================
//  Customers Chart
// ==========================
var optionsCustomers = {
  chart: {
    type: 'bar',
    height: 200,
    toolbar: { show: false },
    sparkline: { enabled: true }
  },
  plotOptions: {
    bar: {
      horizontal: true,
      barHeight: '60%',
      borderRadius: 4
    }
  },
  series: [{
    name: 'Customers',
    data: cVals
  }],
  xaxis: {
    categories: cLabels
  },
  colors: ['#22c55e']
};
new ApexCharts(document.querySelector("#customersChart"), optionsCustomers).render();
