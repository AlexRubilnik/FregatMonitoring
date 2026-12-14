
function FurnaceBaseTrendsDataUpdate(){ 
  furnace_no = document.getElementById('Furnace_No').innerText
  start_time = document.getElementById('start_time').value
  stop_time = document.getElementById('stop_time').value

  data_download_marker_on_off(false); //Показываем маркер "Подождите. Идёт загрузка данных..."
  marker_run=true; //Запускаем бегущий маркер

  if(am5.registry.rootElements[0] != null){
    var root = am5.registry.rootElements[0]
    root.dispose();
  }
    
  var XHR = new XMLHttpRequest()
      XHR.open('GET', '/FregatMonitoringApp/FurnaceBaseTrendsData/'+furnace_no+'/?start='+start_time+'&stop='+stop_time, true);
      //XHR.timeout = 2000;
      XHR.send();

  XHR.onreadystatechange = function() {
      if (this.readyState == 4) {
             //запрос завершён
      }           
      if (this.readyState != 4) return;

      if (this.status != 200) {
        marker_run=false; //Останавливаем бегущий маркер
        data_download_marker_on_off(true); //Скрываем маркер "Подождите. Идёт загрузка данных..."
        alert('Произошла ошибка при загрузке данных!')
        return;
      }  
        
      data = JSON.parse(this.responseText); 
      marker_run=false; //Останавливаем бегущий маркер
      data_download_marker_on_off(true); //Скрываем маркер "Подождите. Идёт загрузка данных..."
      RenderTrends(data)       
  };
  delete(XHR);  
     
}

function data_download_marker_on_off(hidden){
  //Скрываем маркер "Подождите. Идёт загрузка данных..."
  document.getElementById("data-download-marker").hidden = hidden
  document.getElementById("ddm1").hidden = hidden
  document.getElementById("ddm2").hidden = hidden
  document.getElementById("ddm3").hidden = hidden
}

setInterval(function data_download_marker_run(){
  //Бегущий маркер "Подождите. Идёт загрузка данных..."
  if(marker_run) {
      if(document.getElementById("ddm1").hidden==true){ //все точки скрыты
          document.getElementById("ddm1").hidden = false //показываем первую
      } else if(document.getElementById("ddm2").hidden==true) {
          document.getElementById("ddm2").hidden = false //показываем вторую
      } else if(document.getElementById("ddm3").hidden==true) {
          document.getElementById("ddm3").hidden = false //показываем третью
      } else { 
          document.getElementById("ddm1").hidden = true //скрываем все
          document.getElementById("ddm2").hidden = true //скрываем все
          document.getElementById("ddm3").hidden = true //скрываем все
      }
  }
}, 500);


function RenderTrends(series_data){
  // Create root element
  // https://www.amcharts.com/docs/v5/getting-started/#Root_element 
  if(am5.registry.rootElements[0] != null){
    var root = am5.registry.rootElements[0] 
  } else {      
    var root = am5.Root.new("chartdiv");
  }  
  
  root.container.children.clear();
  // Set themes
  // https://www.amcharts.com/docs/v5/concepts/themes/ 
  root.setThemes([
    am5themes_Animated.new(root),
    am5themes_Kelly.new(root)
  ]);           
  
  // Create chart
  // https://www.amcharts.com/docs/v5/charts/xy-chart/
  var chart = root.container.children.push(am5xy.XYChart.new(root, {
    focusable: true,
    panX: true,
    panY: true,
    wheelX: "panX",
    wheelY: "zoomX",
    maxTooltipDistance: 0
  }));

  // Create axes
  // https://www.amcharts.com/docs/v5/charts/xy-chart/axes/
  var xAxis = chart.xAxes.push(am5xy.DateAxis.new(root, {
    maxDeviation: 0.2,
    baseInterval: {
      timeUnit: "second",
      count: 10
    },
    renderer: am5xy.AxisRendererX.new(root, {}),
    tooltip: am5.Tooltip.new(root, {})
  }));
  
  var yAxis1 = chart.yAxes.push(
    am5xy.ValueAxis.new(root, {
    renderer: am5xy.AxisRendererY.new(root, {
      //opposite: true,
      marginBottom: 20,
    })
  }));
  yAxis1.axisHeader.children.push(am5.Label.new(root, {
    text: " ",
    fontWeight: "500"
  }));

  var yAxis2 = chart.yAxes.push(
    am5xy.ValueAxis.new(root, {
    renderer: am5xy.AxisRendererY.new(root, {
      marginBottom: 20, 
    })
  }));
  yAxis2.axisHeader.children.push(am5.Label.new(root, {
    text: " ",
    fontWeight: "500"
  }));
  var yAxis3 = chart.yAxes.push(
    am5xy.ValueAxis.new(root, {
    renderer: am5xy.AxisRendererY.new(root, {
     // opposite: true,
     marginBottom: 20,
    })
  }));
  yAxis3.axisHeader.children.push(am5.Label.new(root, {
    text: " ",
    fontWeight: "500"
  }));
  
  chart.leftAxesContainer.set("layout", root.verticalLayout);
  chart.leftAxesContainer.set("marginBottom", '20px');
  
  // Add series
  // https://www.amcharts.com/docs/v5/charts/xy-chart/series/
  for (var i = 0; i < series_data.length; i++) {

    if (            
       series_data[i][0][0] == "Альфа" ||
       series_data[i][0][0] == "Лямбда" ||
       series_data[i][0][0] == "Круглый дроссель" ||
       series_data[i][0][0] == "На 3 фильтр" ||
       series_data[i][0][0] == "Над дверью" ||
       series_data[i][0][0] == "Горячий дроссель" || 
       series_data[i][0][0] == "Частота дымососа" ||
       series_data[i][0][0] == "Т перед фильтром" 
       ){
           yAxis = yAxis1
       } else if (
        series_data[i][0][0] == "Мощность" ||
        series_data[i][0][0] == "dP на фильтре" ||
        series_data[i][0][0] == "dP на дымососе" ||
        series_data[i][0][0] == "Расход воздуха" ||
        series_data[i][0][0] == "Расход газа" ||
        series_data[i][0][0] == "Расход О2"
       ){
           yAxis = yAxis2
       }
       else if (
        series_data[i][0][0] == "Ток двигателя" ||
        series_data[i][0][0] == "Дельта Т" 
       ){
           yAxis = yAxis3
       }
       else
       {
           yAxis = yAxis2
       }
      

    var series = chart.series.push(am5xy.LineSeries.new(root, {
      name: series_data[i][0][0],
      visible: false,
      xAxis: xAxis,
      yAxis: yAxis,
      valueYField: "value",
      valueXField: "date",
      legendValueText: "{valueY}",
      tooltip: am5.Tooltip.new(root, {
        pointerOrientation: "horizontal",
        labelText: "[bold]{name}[/]\n{categoryX}: {valueY}"
      })
    }));
        
    series.data.setAll(series_data[i][1]);
  
    // Make stuff animate on load
    // https://www.amcharts.com/docs/v5/concepts/animations/
    series.appear();
  }
  
  // Add cursor
  // https://www.amcharts.com/docs/v5/charts/xy-chart/cursor/
  var cursor = chart.set("cursor", am5xy.XYCursor.new(root, {
    behavior: "none"
  }));
  cursor.lineY.set("visible", false);
  
  // Add scrollbar
  // https://www.amcharts.com/docs/v5/charts/xy-chart/scrollbars/
  chart.set("scrollbarX", am5.Scrollbar.new(root, {
    orientation: "horizontal"
  }));
  
  chart.set("scrollbarY", am5.Scrollbar.new(root, {
    orientation: "vertical"
  }));
  
  
  // Add legend
  // https://www.amcharts.com/docs/v5/charts/xy-chart/legend-xy-series/
  var legend = chart.rightAxesContainer.children.push(am5.Legend.new(root, {
    width: 250,
    paddingLeft: 15,
    height: am5.percent(120)
  }));
  
  // When legend item container is hovered, dim all the series except the hovered one
  legend.itemContainers.template.events.on("pointerover", function(e) {
    var itemContainer = e.target;
  
    // As series list is data of a legend, dataContext is series
    var series = itemContainer.dataItem.dataContext;
  
    chart.series.each(function(chartSeries) {
      if (chartSeries != series) {
        chartSeries.strokes.template.setAll({
          strokeOpacity: 0.15,
          stroke: am5.color(0x000000)
        });
      } else {
        chartSeries.strokes.template.setAll({
          strokeWidth: 3
        });
      }
    })
  })
  
  // When legend item container is unhovered, make all series as they are
  legend.itemContainers.template.events.on("pointerout", function(e) {
    var itemContainer = e.target;
    var series = itemContainer.dataItem.dataContext;
  
    chart.series.each(function(chartSeries) {
      chartSeries.strokes.template.setAll({
        strokeOpacity: 1,
        strokeWidth: 1,
        stroke: chartSeries.get("fill")
      });
    });
  })
  
  legend.itemContainers.template.set("width", am5.p100);
  legend.valueLabels.template.setAll({
    //width: am5.p100,
    textAlign: "right",
    fontSize: 15,
    fontWeight: "400"
  });
  legend.labels.template.setAll({
    width: am5.p100,
    fontSize: 15,
    fontWeight: "400"
  });
  
  // It's is important to set legend data after all the events are set on template, otherwise events won't be copied
  legend.data.setAll(chart.series.values);
  
  
  // Make stuff animate on load
  // https://www.amcharts.com/docs/v5/concepts/animations/
  chart.appear(1000, 100);
            
  var exporting = am5plugins_exporting.Exporting.new(root, {
    menu: am5plugins_exporting.ExportingMenu.new(root, {}),
    jpgOptions: {
      quality: 1,
      maintainPixelRatio: true
    },
    dataSource: data  
  });
            
}

am5.ready(function() {

  FurnaceBaseTrendsDataUpdate();
 
}); // end am5.ready()