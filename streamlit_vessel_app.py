# Complete Maritime Vessel Sensor Monitoring App with PDF Export
import streamlit as st
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from io import BytesIO
import json

# ReportLab imports for PDF generation
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, PageBreak
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib import colors

# ==================== INITIALIZATION ====================
if 'sensor_readings' not in st.session_state:
    st.session_state.sensor_readings = []

# ==================== BUSINESS LOGIC FUNCTIONS ====================
def add_sensor_reading(vessel_id, engine_temp, fuel_consumption, speed, 
                       oil_pressure, battery_voltage, gps_lat, gps_lon):
    """Add a new sensor reading to the database"""
    reading = {
        'timestamp': datetime.now().isoformat(),
        'vessel_id': vessel_id,
        'engine_temp': engine_temp,
        'fuel_consumption': fuel_consumption,
        'speed': speed,
        'oil_pressure': oil_pressure,
        'battery_voltage': battery_voltage,
        'gps_lat': gps_lat,
        'gps_lon': gps_lon,
        'status': 'normal'
    }
    
    # Check for anomalies
    if engine_temp > 95 or engine_temp < 60:
        reading['status'] = 'warning'
    if oil_pressure < 30:
        reading['status'] = 'critical'
    
    st.session_state.sensor_readings.append(reading)
    return reading

def get_vessel_readings(vessel_id):
    """Get all readings for a specific vessel"""
    return [r for r in st.session_state.sensor_readings if r['vessel_id'] == vessel_id]

def get_all_readings():
    """Get all sensor readings"""
    return st.session_state.sensor_readings

def calculate_statistics(vessel_id):
    """Calculate statistics for a vessel"""
    readings = get_vessel_readings(vessel_id)
    if not readings:
        return None
    
    df = pd.DataFrame(readings)
    
    stats = {
        'vessel_id': vessel_id,
        'total_readings': len(readings),
        'avg_engine_temp': df['engine_temp'].mean(),
        'max_engine_temp': df['engine_temp'].max(),
        'min_engine_temp': df['engine_temp'].min(),
        'avg_fuel_consumption': df['fuel_consumption'].mean(),
        'total_fuel_used': df['fuel_consumption'].sum(),
        'avg_speed': df['speed'].mean(),
        'max_speed': df['speed'].max(),
        'avg_oil_pressure': df['oil_pressure'].mean(),
        'avg_battery_voltage': df['battery_voltage'].mean(),
        'warning_count': len(df[df['status'] == 'warning']),
        'critical_count': len(df[df['status'] == 'critical'])
    }
    return stats

def generate_report(vessel_id, start_date, end_date):
    """Generate a comprehensive vessel report"""
    readings = get_vessel_readings(vessel_id)
    if not readings:
        return None
    
    df = pd.DataFrame(readings)
    df['timestamp'] = pd.to_datetime(df['timestamp'])
    
    # Filter by date range
    df = df[(df['timestamp'] >= start_date) & (df['timestamp'] <= end_date)]
    
    if df.empty:
        return None
    
    report = {
        'vessel_id': vessel_id,
        'report_period': f"{start_date.date()} to {end_date.date()}",
        'generated_at': datetime.now().isoformat(),
        'summary': {
            'total_readings': len(df),
            'operational_hours': len(df) * 0.5,
            'total_distance_nm': df['speed'].sum() * 0.5,
            'total_fuel_consumed': df['fuel_consumption'].sum(),
            'fuel_efficiency': df['fuel_consumption'].sum() / (df['speed'].sum() * 0.5) if df['speed'].sum() > 0 else 0
        },
        'engine_performance': {
            'avg_temperature': df['engine_temp'].mean(),
            'max_temperature': df['engine_temp'].max(),
            'min_temperature': df['engine_temp'].min(),
            'temp_std_dev': df['engine_temp'].std(),
            'avg_oil_pressure': df['oil_pressure'].mean(),
            'min_oil_pressure': df['oil_pressure'].min()
        },
        'navigation': {
            'avg_speed': df['speed'].mean(),
            'max_speed': df['speed'].max(),
            'min_speed': df['speed'].min(),
            'start_position': {'lat': df.iloc[0]['gps_lat'], 'lon': df.iloc[0]['gps_lon']},
            'end_position': {'lat': df.iloc[-1]['gps_lat'], 'lon': df.iloc[-1]['gps_lon']}
        },
        'alerts': {
            'warning_count': len(df[df['status'] == 'warning']),
            'critical_count': len(df[df['status'] == 'critical']),
            'normal_count': len(df[df['status'] == 'normal'])
        },
        'electrical': {
            'avg_battery_voltage': df['battery_voltage'].mean(),
            'min_battery_voltage': df['battery_voltage'].min()
        }
    }
    
    return report

def export_report_to_json(report):
    """Export report as JSON"""
    return json.dumps(report, indent=2)

def export_readings_to_csv(vessel_id):
    """Export readings to CSV"""
    readings = get_vessel_readings(vessel_id)
    df = pd.DataFrame(readings)
    return df.to_csv(index=False)

# ==================== PDF GENERATION FUNCTION ====================
def create_vessel_pdf_report(report, vessel_readings):
    """Create a PDF report from vessel data"""
    pdf_buffer = BytesIO()
    doc = SimpleDocTemplate(pdf_buffer, pagesize=letter,
                           rightMargin=72, leftMargin=72,
                           topMargin=72, bottomMargin=18)
    
    elements = []
    styles = getSampleStyleSheet()
    
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=24,
        textColor=colors.HexColor('#003366'),
        spaceAfter=30,
        alignment=1
    )
    
    heading_style = ParagraphStyle(
        'CustomHeading',
        parent=styles['Heading2'],
        fontSize=14,
        textColor=colors.HexColor('#003366'),
        spaceAfter=12,
        spaceBefore=12
    )
    
    # Title
    title = Paragraph("MARITIME VESSEL SENSOR REPORT", title_style)
    elements.append(title)
    elements.append(Spacer(1, 0.2*inch))
    
    # Report Header
    header_data = [
        ['Vessel ID:', report['vessel_id']],
        ['Report Period:', report['report_period']],
        ['Generated:', report['generated_at'][:19]],
        ['Total Readings:', str(report['summary']['total_readings'])]
    ]
    
    header_table = Table(header_data, colWidths=[2*inch, 4*inch])
    header_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (0, -1), colors.HexColor('#E8F4F8')),
        ('TEXTCOLOR', (0, 0), (-1, -1), colors.black),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 10),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 12),
        ('GRID', (0, 0), (-1, -1), 1, colors.black)
    ]))
    elements.append(header_table)
    elements.append(Spacer(1, 0.3*inch))
    
    # Summary Section
    elements.append(Paragraph("VOYAGE SUMMARY", heading_style))
    summary_data = [
        ['Metric', 'Value', 'Unit'],
        ['Operational Hours', f"{report['summary']['operational_hours']:.1f}", 'hours'],
        ['Total Distance', f"{report['summary']['total_distance_nm']:.1f}", 'nautical miles'],
        ['Fuel Consumed', f"{report['summary']['total_fuel_consumed']:.1f}", 'liters'],
        ['Fuel Efficiency', f"{report['summary']['fuel_efficiency']:.2f}", 'L/nm']
    ]
    
    summary_table = Table(summary_data, colWidths=[2.5*inch, 2*inch, 1.5*inch])
    summary_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#003366')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 12),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
        ('GRID', (0, 0), (-1, -1), 1, colors.black),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#F0F0F0')])
    ]))
    elements.append(summary_table)
    elements.append(Spacer(1, 0.3*inch))
    
    # Engine Performance
    elements.append(Paragraph("ENGINE PERFORMANCE", heading_style))
    engine_data = [
        ['Parameter', 'Avg', 'Max', 'Min', 'Unit'],
        ['Temperature', 
         f"{report['engine_performance']['avg_temperature']:.1f}",
         f"{report['engine_performance']['max_temperature']:.1f}",
         f"{report['engine_performance']['min_temperature']:.1f}",
         '°C'],
        ['Oil Pressure',
         f"{report['engine_performance']['avg_oil_pressure']:.1f}",
         '-',
         f"{report['engine_performance']['min_oil_pressure']:.1f}",
         'PSI']
    ]
    
    engine_table = Table(engine_data, colWidths=[1.8*inch, 1.2*inch, 1.2*inch, 1.2*inch, 0.8*inch])
    engine_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#003366')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 11),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
        ('GRID', (0, 0), (-1, -1), 1, colors.black),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#F0F0F0')])
    ]))
    elements.append(engine_table)
    elements.append(Spacer(1, 0.3*inch))
    
    # Navigation Section
    elements.append(Paragraph("NAVIGATION SUMMARY", heading_style))
    nav_data = [
        ['Metric', 'Value', 'Unit'],
        ['Average Speed', f"{report['navigation']['avg_speed']:.1f}", 'knots'],
        ['Max Speed', f"{report['navigation']['max_speed']:.1f}", 'knots'],
        ['Start Position', f"{report['navigation']['start_position']['lat']:.4f}, {report['navigation']['start_position']['lon']:.4f}", 'lat, lon'],
        ['End Position', f"{report['navigation']['end_position']['lat']:.4f}, {report['navigation']['end_position']['lon']:.4f}", 'lat, lon']
    ]
    
    nav_table = Table(nav_data, colWidths=[2.5*inch, 2.5*inch, 1.5*inch])
    nav_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#003366')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 11),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
        ('GRID', (0, 0), (-1, -1), 1, colors.black),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#F0F0F0')])
    ]))
    elements.append(nav_table)
    elements.append(Spacer(1, 0.3*inch))
    
    # Alerts Section
    elements.append(Paragraph("ALERTS & WARNINGS", heading_style))
    alert_data = [
        ['Alert Type', 'Count'],
        ['Normal Status', str(report['alerts']['normal_count'])],
        ['Warnings', str(report['alerts']['warning_count'])],
        ['Critical', str(report['alerts']['critical_count'])]
    ]
    
    alert_table = Table(alert_data, colWidths=[3*inch, 2*inch])
    alert_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#003366')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 11),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('BACKGROUND', (0, 1), (0, 1), colors.HexColor('#90EE90')),
        ('BACKGROUND', (0, 2), (-1, 2), colors.HexColor('#FFD700')),
        ('BACKGROUND', (0, 3), (-1, 3), colors.HexColor('#FF6B6B')),
        ('GRID', (0, 0), (-1, -1), 1, colors.black)
    ]))
    elements.append(alert_table)
    elements.append(Spacer(1, 0.3*inch))
    
    # Detailed Sensor Readings
    if vessel_readings and len(vessel_readings) > 0:
        elements.append(PageBreak())
        elements.append(Paragraph("DETAILED SENSOR READINGS (Last 20)", heading_style))
        
        readings_df = pd.DataFrame(vessel_readings)
        readings_data = [['Timestamp', 'Temp', 'Fuel', 'Speed', 'Oil', 'Battery', 'Status']]
        
        for idx, row in readings_df.tail(20).iterrows():
            readings_data.append([
                str(row['timestamp'])[:19],
                f"{row['engine_temp']:.1f}",
                f"{row['fuel_consumption']:.1f}",
                f"{row['speed']:.1f}",
                f"{row['oil_pressure']:.1f}",
                f"{row['battery_voltage']:.1f}",
                row['status'][:4].upper()
            ])
        
        readings_table = Table(readings_data, colWidths=[1.4*inch, 0.7*inch, 0.7*inch, 0.7*inch, 0.7*inch, 0.8*inch, 0.7*inch])
        readings_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#003366')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 8),
            ('FONTSIZE', (0, 1), (-1, -1), 7),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 8),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.black),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#F5F5F5')])
        ]))
        elements.append(readings_table)
    
    # Footer
    elements.append(Spacer(1, 0.5*inch))
    footer_text = Paragraph(
        f"<i>Report generated on {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</i>",
        styles['Normal']
    )
    elements.append(footer_text)
    
    doc.build(elements)
    pdf_buffer.seek(0)
    return pdf_buffer

# ==================== STREAMLIT UI ====================
st.set_page_config(page_title="Vessel Sensor Monitoring", layout="wide")
st.title("🚢 Maritime Vessel Sensor Monitoring & Reporting System")

# Sidebar
menu = st.sidebar.selectbox("Menu", 
    ["📊 Dashboard", "➕ Add Sensor Data", "📈 Statistics", "📄 Generate Report"])

if st.sidebar.button("Load Sample Data"):
    vessel_ids = ['VES001', 'VES002']
    for _ in range(20):
        vessel_id = np.random.choice(vessel_ids)
        add_sensor_reading(
            vessel_id=vessel_id,
            engine_temp=np.random.uniform(70, 100),
            fuel_consumption=np.random.uniform(10, 50),
            speed=np.random.uniform(5, 20),
            oil_pressure=np.random.uniform(28, 45),
            battery_voltage=np.random.uniform(23, 28),
            gps_lat=np.random.uniform(18.0, 20.0),
            gps_lon=np.random.uniform(72.0, 74.0)
        )
    st.sidebar.success("✅ Sample data loaded!")

# ==================== DASHBOARD VIEW ====================
if menu == "📊 Dashboard":
    st.header("Real-Time Sensor Dashboard")
    
    all_readings = get_all_readings()
    
    if not all_readings:
        st.info("No sensor data available. Click 'Load Sample Data' in the sidebar to start.")
    else:
        df = pd.DataFrame(all_readings)
        
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("Total Readings", len(df))
        with col2:
            st.metric("Active Vessels", df['vessel_id'].nunique())
        with col3:
            critical_count = len(df[df['status'] == 'critical'])
            st.metric("Critical Alerts", critical_count, delta=None if critical_count == 0 else "Alert", delta_color="inverse")
        with col4:
            warning_count = len(df[df['status'] == 'warning'])
            st.metric("Warnings", warning_count)
        
        st.subheader("Recent Sensor Readings")
        st.dataframe(df.tail(10).sort_values('timestamp', ascending=False), use_container_width=True)
        
        st.subheader("Vessel Locations")
        if 'gps_lat' in df.columns and 'gps_lon' in df.columns:
            latest_positions = df.groupby('vessel_id').last().reset_index()
            map_data = latest_positions[['gps_lat', 'gps_lon']].rename(
                columns={'gps_lat': 'lat', 'gps_lon': 'lon'}
            )
            st.map(map_data)
        
        st.subheader("Active Alerts")
        alerts = df[df['status'].isin(['warning', 'critical'])]
        if not alerts.empty:
            st.warning(f"⚠️ {len(alerts)} active alerts")
            st.dataframe(alerts[['timestamp', 'vessel_id', 'status', 'engine_temp', 'oil_pressure']], 
                        use_container_width=True)
        else:
            st.success("✅ All systems operating normally")

# ==================== ADD SENSOR DATA VIEW ====================
elif menu == "➕ Add Sensor Data":
    st.header("Add New Sensor Reading")
    
    with st.form("sensor_form"):
        col1, col2 = st.columns(2)
        
        with col1:
            vessel_id = st.text_input("Vessel ID", "VES001")
            engine_temp = st.number_input("Engine Temperature (°C)", 60.0, 120.0, 85.0)
            fuel_consumption = st.number_input("Fuel Consumption (L/hr)", 0.0, 100.0, 25.0)
            speed = st.number_input("Speed (knots)", 0.0, 30.0, 12.0)
        
        with col2:
            oil_pressure = st.number_input("Oil Pressure (PSI)", 0.0, 60.0, 35.0)
            battery_voltage = st.number_input("Battery Voltage (V)", 20.0, 30.0, 24.5)
            gps_lat = st.number_input("GPS Latitude", -90.0, 90.0, 19.0760)
            gps_lon = st.number_input("GPS Longitude", -180.0, 180.0, 72.8777)
        
        submit = st.form_submit_button("Submit Sensor Reading")
        
        if submit:
            reading = add_sensor_reading(
                vessel_id, engine_temp, fuel_consumption, speed,
                oil_pressure, battery_voltage, gps_lat, gps_lon
            )
            
            if reading['status'] == 'critical':
                st.error(f"🚨 CRITICAL: Reading recorded with critical status!")
            elif reading['status'] == 'warning':
                st.warning(f"⚠️ WARNING: Reading recorded with warning status")
            else:
                st.success(f"✅ Sensor reading recorded successfully for {vessel_id}")
            
            st.json(reading)

# ==================== STATISTICS VIEW ====================
elif menu == "📈 Statistics":
    st.header("Vessel Statistics")
    
    all_readings = get_all_readings()
    if not all_readings:
        st.info("No data available for statistics. Load sample data first.")
    else:
        df = pd.DataFrame(all_readings)
        vessels = df['vessel_id'].unique()
        
        selected_vessel = st.selectbox("Select Vessel", vessels)
        
        if st.button("Calculate Statistics"):
            stats = calculate_statistics(selected_vessel)
            
            if stats:
                st.subheader(f"Statistics for {selected_vessel}")
                
                col1, col2, col3 = st.columns(3)
                
                with col1:
                    st.metric("Total Readings", stats['total_readings'])
                    st.metric("Avg Engine Temp", f"{stats['avg_engine_temp']:.1f}°C")
                    st.metric("Max Engine Temp", f"{stats['max_engine_temp']:.1f}°C")
                
                with col2:
                    st.metric("Avg Fuel Consumption", f"{stats['avg_fuel_consumption']:.1f} L/hr")
                    st.metric("Total Fuel Used", f"{stats['total_fuel_used']:.1f} L")
                    st.metric("Avg Speed", f"{stats['avg_speed']:.1f} knots")
                
                with col3:
                    st.metric("Avg Oil Pressure", f"{stats['avg_oil_pressure']:.1f} PSI")
                    st.metric("Warnings", stats['warning_count'])
                    st.metric("Critical Alerts", stats['critical_count'])
                
                st.json(stats)

# ==================== GENERATE REPORT VIEW ====================
elif menu == "📄 Generate Report":
    st.header("Generate Vessel Report")
    
    all_readings = get_all_readings()
    if not all_readings:
        st.info("No data available. Load sample data first.")
    else:
        df = pd.DataFrame(all_readings)
        vessels = df['vessel_id'].unique()
        
        vessel_id = st.selectbox("Select Vessel", vessels)
        
        col1, col2 = st.columns(2)
        with col1:
            start_date = st.date_input("Start Date", datetime.now() - timedelta(days=7))
        with col2:
            end_date = st.date_input("End Date", datetime.now())
        
        if st.button("Generate Report"):
            start_datetime = datetime.combine(start_date, datetime.min.time())
            end_datetime = datetime.combine(end_date, datetime.max.time())
            
            report = generate_report(vessel_id, start_datetime, end_datetime)
            vessel_readings = get_vessel_readings(vessel_id)
            
            if report:
                st.success(f"✅ Report generated for {vessel_id}")
                
                st.subheader("Report Summary")
                col1, col2, col3 = st.columns(3)
                with col1:
                    st.metric("Total Readings", report['summary']['total_readings'])
                    st.metric("Operational Hours", f"{report['summary']['operational_hours']:.1f}")
                with col2:
                    st.metric("Distance Covered", f"{report['summary']['total_distance_nm']:.1f} nm")
                    st.metric("Fuel Consumed", f"{report['summary']['total_fuel_consumed']:.1f} L")
                with col3:
                    st.metric("Fuel Efficiency", f"{report['summary']['fuel_efficiency']:.2f} L/nm")
                
                st.subheader("Engine Performance")
                col1, col2, col3 = st.columns(3)
                with col1:
                    st.metric("Avg Temperature", f"{report['engine_performance']['avg_temperature']:.1f}°C")
                with col2:
                    st.metric("Max Temperature", f"{report['engine_performance']['max_temperature']:.1f}°C")
                with col3:
                    st.metric("Avg Oil Pressure", f"{report['engine_performance']['avg_oil_pressure']:.1f} PSI")
                
                st.subheader("Alerts Summary")
                alert_data = pd.DataFrame([report['alerts']])
                st.dataframe(alert_data, use_container_width=True)
                
                st.subheader("Export Report")
                col1, col2, col3 = st.columns(3)
                
                with col1:
                    try:
                        pdf_buffer = create_vessel_pdf_report(report, vessel_readings)
                        st.download_button(
                            label="📥 Download PDF Report",
                            data=pdf_buffer,
                            file_name=f"vessel_report_{vessel_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf",
                            mime="application/pdf"
                        )
                    except Exception as e:
                        st.error(f"PDF Error: {str(e)}")
                
                with col2:
                    json_report = export_report_to_json(report)
                    st.download_button(
                        label="📥 Download JSON Report",
                        data=json_report,
                        file_name=f"vessel_report_{vessel_id}_{datetime.now().strftime('%Y%m%d')}.json",
                        mime="application/json"
                    )
                
                with col3:
                    csv_data = export_readings_to_csv(vessel_id)
                    st.download_button(
                        label="📥 Download CSV Data",
                        data=csv_data,
                        file_name=f"sensor_data_{vessel_id}_{datetime.now().strftime('%Y%m%d')}.csv",
                        mime="text/csv"
                    )
                
                with st.expander("View Full Report JSON"):
                    st.json(report)
            else:
                st.warning("No data found for the selected period.")
