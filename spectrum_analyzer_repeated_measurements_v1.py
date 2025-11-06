"""
FSW Spectrum Analyzer - Repeated Max Hold Measurements Script
This script performs repeated Max Hold measurements at configurable intervals,
saving all results to CSV files with timestamps and peak data tracking.

Features:
- Configurable frequency range and number of points
- Repeated measurements at specified intervals
- All measurements saved in single CSV with separate columns
- Peak power tracking CSV with frequency and timestamp
"""

from RsFsw import *
import time
import os
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from datetime import datetime

# Replace with your instrument's IP address or resource name
INSTRUMENT_ADDRESS = 'TCPIP::192.168.255.129::INSTR'  # Your FSW IP

def clear_max_hold_trace(fsw):
    """Attempt to clear Max Hold trace using multiple methods"""
    try:
        fsw.utilities.write_str("DISP:WIND1:TRAC1:MODE:MAXH:CLE")
        return True
    except Exception as e1:
        try:
            fsw.utilities.write_str("CALC:FEED 'TRAC1'")
            fsw.utilities.write_str("CALC:TRAC:CLE")
            return True
        except Exception as e2:
            try:
                fsw.utilities.write_str("TRAC:CLE TRAC1")
                return True
            except Exception as e3:
                print(f"  Warning: Could not clear trace: {e3}")
                return False

def set_max_hold_mode(fsw):
    """Set Trace 1 to Max Hold mode using multiple methods"""
    try:
        fsw.utilities.write_str("DISP:WIND1:TRAC1:MODE MAXH")
        return True
    except Exception as e1:
        try:
            fsw.utilities.write_str("DISP:TRAC1:MODE MAXH")
            return True
        except Exception as e2:
            try:
                fsw.utilities.write_str("CALC:FEED 'TRAC1'")
                fsw.utilities.write_str("DISP:TRAC:MODE MAXH")
                return True
            except Exception as e3:
                print(f"  Warning: Could not set Max Hold: {e3}")
                return False

def read_trace_data(fsw):
    """Read trace data using multiple methods"""
    try:
        raw_trace = fsw.utilities.query_str("TRACE:DATA? TRACE1").strip()
        return raw_trace
    except Exception as e1:
        try:
            fsw.utilities.write_str("CALC:FEED 'TRACE1'")
            raw_trace = fsw.utilities.query_str("CALC:DATA:TRACE? TRACE1").strip()
            return raw_trace
        except Exception as e2:
            try:
                fsw.utilities.write_str("FORM REAL,32")
                raw_trace = fsw.utilities.query_str("TRACE? TRACE1").strip()
                return raw_trace
            except Exception as e3:
                try:
                    raw_trace = fsw.utilities.query_str("CALC:DATA?").strip()
                    return raw_trace
                except Exception as e4:
                    raw_trace = fsw.utilities.query_str("DISP:WIND:TRACE:DATA? TRACE1").strip()
                    return raw_trace

def get_user_float(prompt, min_value=None, max_value=None):
    """Get a float input from user with validation"""
    while True:
        try:
            value_str = input(prompt)
            value = float(value_str)
            if min_value is not None and value < min_value:
                print(f"Value must be >= {min_value}. Please try again.")
                continue
            if max_value is not None and value > max_value:
                print(f"Value must be <= {max_value}. Please try again.")
                continue
            return value
        except ValueError:
            print("Invalid input. Please enter a number.")

def get_user_int(prompt, min_value=None, max_value=None):
    """Get an integer input from user with validation"""
    while True:
        try:
            value_str = input(prompt)
            value = int(value_str)
            if min_value is not None and value < min_value:
                print(f"Value must be >= {min_value}. Please try again.")
                continue
            if max_value is not None and value > max_value:
                print(f"Value must be <= {max_value}. Please try again.")
                continue
            return value
        except ValueError:
            print("Invalid input. Please enter an integer.")

def main():
    fsw = None
    try:
        print("=" * 70)
        print("FSW SPECTRUM ANALYZER - REPEATED MAX HOLD MEASUREMENTS")
        print("=" * 70)
        
        # Connect to the FSW instrument
        print(f"\nConnecting to instrument at {INSTRUMENT_ADDRESS}...")
        fsw = RsFsw(INSTRUMENT_ADDRESS, reset=False)
        
        # Check instrument identity
        print(f"Connected to: {fsw.utilities.idn_string}")
        
        # Enable display updates
        print("\nEnabling display updates...")
        fsw.system.display.update.set(True)
        
        # Enable touchscreen for local control
        print("Enabling touchscreen (local control)...")
        try:
            fsw.utilities.write_str("SYST:DISP:UPD ON")
            fsw.utilities.write_str("SYST:TSL ON")
            print("✓ Touchscreen enabled")
        except Exception as e:
            print(f"Note: Touchscreen setting: {e}")
        
        # Switch to Spectrum Analyzer mode
        print("\nSwitching to Spectrum Analyzer mode...")
        try:
            fsw.utilities.write_str("INST:SEL 'SAN'")
            time.sleep(2)
            current_mode = fsw.utilities.query_str("INST:SEL?").strip().strip("'\"")
            print(f"✓ Current mode: {current_mode}")
        except Exception as e:
            print(f"Note: {str(e)}")
            print("Instrument might already be in Spectrum Analyzer mode")
        
        # ===================================================================
        # CONFIGURATION SECTION
        # ===================================================================
        print("\n" + "=" * 70)
        print("SPECTRUM CONFIGURATION")
        print("=" * 70)
        
        # Get frequency range
        print("\nEnter frequency range:")
        start_freq_mhz = get_user_float("  Start frequency (MHz, e.g., 100 for 100 MHz): ", min_value=0)
        stop_freq_mhz = get_user_float("  Stop frequency (MHz, e.g., 1000 for 1 GHz): ", min_value=start_freq_mhz)
        
        # Convert MHz to Hz for instrument commands
        start_freq = start_freq_mhz * 1e6
        stop_freq = stop_freq_mhz * 1e6
        
        # Get number of points
        num_points = get_user_int("\nEnter number of measurement points (e.g., 1001): ", min_value=2, max_value=100001)
        
        print(f"\n✓ Frequency range: {start_freq_mhz:.3f} MHz to {stop_freq_mhz:.3f} MHz")
        print(f"✓ Number of points: {num_points}")
        
        # Configure spectrum analyzer
        print("\nConfiguring spectrum analyzer...")
        fsw.utilities.write_str(f"SENS:FREQ:STAR {start_freq}")
        fsw.utilities.write_str(f"SENS:FREQ:STOP {stop_freq}")
        fsw.utilities.write_str(f"SENS:SWE:POIN {num_points}")
        
        # Verify configuration
        configured_start = float(fsw.utilities.query_str("SENS:FREQ:STAR?").strip())
        configured_stop = float(fsw.utilities.query_str("SENS:FREQ:STOP?").strip())
        configured_points = int(fsw.utilities.query_str("SENS:SWE:POIN?").strip())
        
        print(f"✓ Configured start: {configured_start/1e6:.3f} MHz")
        print(f"✓ Configured stop: {configured_stop/1e6:.3f} MHz")
        print(f"✓ Configured points: {configured_points}")
        
        # ===================================================================
        # BANDWIDTH CONFIGURATION
        # ===================================================================
        print("\n" + "=" * 70)
        print("BANDWIDTH CONFIGURATION")
        print("=" * 70)
        
        # Configure Resolution Bandwidth (RBW)
        print("\nResolution Bandwidth (RBW) Configuration:")
        rbw_manual = input("  Set RBW manually? (y/n, default=auto): ").strip().lower()
        
        if rbw_manual == 'y':
            # Manual RBW
            rbw_khz = get_user_float("  Enter RBW value (kHz, e.g., 100): ", min_value=0.001)
            rbw_hz = rbw_khz * 1e3
            
            print(f"\nConfiguring manual RBW: {rbw_khz} kHz...")
            fsw.utilities.write_str("SENS:BAND:RES:AUTO OFF")
            fsw.utilities.write_str(f"SENS:BAND:RES {rbw_hz}")
            
            # Verify RBW
            configured_rbw = float(fsw.utilities.query_str("SENS:BAND:RES?").strip())
            print(f"✓ Configured RBW: {configured_rbw/1e3:.3f} kHz")
        else:
            # Auto RBW
            print("\nUsing automatic RBW...")
            fsw.utilities.write_str("SENS:BAND:RES:AUTO ON")
            configured_rbw = float(fsw.utilities.query_str("SENS:BAND:RES?").strip())
            print(f"✓ Auto RBW: {configured_rbw/1e3:.3f} kHz")
        
        # Configure Video Bandwidth (VBW)
        print("\nVideo Bandwidth (VBW) Configuration:")
        vbw_option = input("  VBW setting (1=Auto, 2=VBW=RBW, 3=Manual VBW/RBW ratio, 4=Manual VBW value): ").strip()
        
        if vbw_option == '1':
            # Auto VBW
            print("\nUsing automatic VBW...")
            fsw.utilities.write_str("SENS:BAND:VID:AUTO ON")
            configured_vbw = float(fsw.utilities.query_str("SENS:BAND:VID?").strip())
            print(f"✓ Auto VBW: {configured_vbw/1e3:.3f} kHz")
            vbw_rbw_ratio = configured_vbw / configured_rbw
            print(f"✓ VBW/RBW ratio: {vbw_rbw_ratio:.2f}")
            
        elif vbw_option == '2':
            # VBW = RBW
            print("\nSetting VBW = RBW...")
            fsw.utilities.write_str("SENS:BAND:VID:AUTO OFF")
            fsw.utilities.write_str(f"SENS:BAND:VID {configured_rbw}")
            configured_vbw = float(fsw.utilities.query_str("SENS:BAND:VID?").strip())
            print(f"✓ VBW: {configured_vbw/1e3:.3f} kHz (VBW = RBW)")
            
        elif vbw_option == '3':
            # Manual VBW/RBW ratio
            vbw_rbw_ratio = get_user_float("  Enter VBW/RBW ratio (e.g., 0.1, 1, 3): ", min_value=0.001, max_value=1000)
            vbw_hz = configured_rbw * vbw_rbw_ratio
            
            print(f"\nSetting VBW/RBW ratio to {vbw_rbw_ratio}...")
            fsw.utilities.write_str("SENS:BAND:VID:AUTO OFF")
            fsw.utilities.write_str(f"SENS:BAND:VID {vbw_hz}")
            configured_vbw = float(fsw.utilities.query_str("SENS:BAND:VID?").strip())
            print(f"✓ VBW: {configured_vbw/1e3:.3f} kHz")
            print(f"✓ VBW/RBW ratio: {configured_vbw/configured_rbw:.2f}")
            
        elif vbw_option == '4':
            # Manual VBW value
            vbw_khz = get_user_float("  Enter VBW value (kHz, e.g., 30): ", min_value=0.001)
            vbw_hz = vbw_khz * 1e3
            
            print(f"\nSetting manual VBW: {vbw_khz} kHz...")
            fsw.utilities.write_str("SENS:BAND:VID:AUTO OFF")
            fsw.utilities.write_str(f"SENS:BAND:VID {vbw_hz}")
            configured_vbw = float(fsw.utilities.query_str("SENS:BAND:VID?").strip())
            print(f"✓ VBW: {configured_vbw/1e3:.3f} kHz")
            print(f"✓ VBW/RBW ratio: {configured_vbw/configured_rbw:.2f}")
        else:
            # Default to auto
            print("\nInvalid option. Using automatic VBW...")
            fsw.utilities.write_str("SENS:BAND:VID:AUTO ON")
            configured_vbw = float(fsw.utilities.query_str("SENS:BAND:VID?").strip())
            print(f"✓ Auto VBW: {configured_vbw/1e3:.3f} kHz")
        
        # ===================================================================
        # MEASUREMENT TIMING CONFIGURATION
        # ===================================================================
        print("\n" + "=" * 70)
        print("MEASUREMENT TIMING CONFIGURATION")
        print("=" * 70)
        
        # Get Max Hold duration
        maxhold_duration = get_user_float("\nEnter Max Hold duration per measurement (seconds, e.g., 10): ", min_value=0.1)
        
        # Get repeat configuration
        num_measurements = get_user_int("\nEnter number of measurements to perform (e.g., 5): ", min_value=1)
        
        if num_measurements > 1:
            interval_minutes = get_user_float("\nEnter interval between measurements (minutes, e.g., 5): ", min_value=0.1)
            interval_seconds = interval_minutes * 60
        else:
            interval_seconds = 0
        
        print(f"\n✓ Max Hold duration: {maxhold_duration} seconds")
        print(f"✓ Number of measurements: {num_measurements}")
        if num_measurements > 1:
            print(f"✓ Interval between measurements: {interval_minutes} minutes ({interval_seconds} seconds)")
            total_time_minutes = (maxhold_duration * num_measurements + interval_seconds * (num_measurements - 1)) / 60
            print(f"✓ Estimated total time: {total_time_minutes:.1f} minutes")
        
        # ===================================================================
        # PREPARE DATA STRUCTURES
        # ===================================================================
        script_dir = os.path.dirname(os.path.abspath(__file__))
        session_timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # Create frequency axis
        freq_axis = np.linspace(configured_start, configured_stop, configured_points)
        
        # DataFrame to store all measurements (will add columns for each measurement)
        all_measurements_df = pd.DataFrame({
            'Point': range(1, configured_points + 1),
            'Frequency_Hz': freq_axis,
            'Frequency_MHz': freq_axis / 1e6
        })
        
        # List to store peak data for each measurement
        peak_data_list = []
        
        # ===================================================================
        # CONFIGURE TRACE 1 FOR MAX HOLD
        # ===================================================================
        print("\n" + "=" * 70)
        print("CONFIGURING TRACE 1")
        print("=" * 70)
        
        print("\nEnabling Trace 1...")
        fsw.utilities.write_str("DISP:TRAC1:STAT ON")
        
        print("Setting Trace 1 to Max Hold mode...")
        if set_max_hold_mode(fsw):
            print("✓ Trace 1 set to Max Hold mode")
        
        # ===================================================================
        # PERFORM REPEATED MEASUREMENTS
        # ===================================================================
        print("\n" + "=" * 70)
        print("STARTING REPEATED MEASUREMENTS")
        print("=" * 70)
        
        for measurement_num in range(1, num_measurements + 1):
            print(f"\n{'=' * 70}")
            print(f"MEASUREMENT {measurement_num} of {num_measurements}")
            print(f"{'=' * 70}")
            
            measurement_start_time = datetime.now()
            measurement_timestamp = measurement_start_time.strftime("%Y-%m-%d %H:%M:%S")
            
            # Clear Max Hold trace
            print("\nClearing Max Hold trace...")
            if clear_max_hold_trace(fsw):
                print("✓ Max Hold trace cleared")
            
            # Set continuous trigger mode
            print("Setting continuous trigger mode...")
            fsw.utilities.write_str("INIT:CONT ON")
            print("✓ Continuous trigger enabled")
            
            # Run Max Hold measurement
            print(f"\nRunning Max Hold for {maxhold_duration} seconds...")
            print("(The instrument will continuously sweep and update Max Hold)")
            
            start_time = time.time()
            last_update = 0
            
            while True:
                elapsed = time.time() - start_time
                
                if elapsed >= maxhold_duration:
                    break
                
                # Update progress every second
                if int(elapsed) > last_update:
                    last_update = int(elapsed)
                    remaining = maxhold_duration - elapsed
                    progress = (elapsed / maxhold_duration) * 100
                    print(f"  Progress: {progress:.1f}% | Elapsed: {elapsed:.1f}s | Remaining: {remaining:.1f}s")
                
                time.sleep(0.1)
            
            print("\n✓ Measurement completed!")
            
            # Stop continuous trigger
            print("Stopping continuous trigger...")
            fsw.utilities.write_str("INIT:CONT OFF")
            print("✓ Continuous trigger stopped")
            
            # Read trace data
            print("\nReading trace data...")
            raw_trace = read_trace_data(fsw)
            y_dbm = np.array([float(v) for v in raw_trace.split(",")])
            print(f"✓ Read {len(y_dbm)} data points")
            
            # Statistics
            min_power = np.min(y_dbm)
            max_power = np.max(y_dbm)
            avg_power = np.mean(y_dbm)
            std_power = np.std(y_dbm)
            
            print(f"\nMeasurement {measurement_num} Statistics:")
            print(f"  Min: {min_power:.2f} dBm")
            print(f"  Max: {max_power:.2f} dBm")
            print(f"  Avg: {avg_power:.2f} dBm")
            print(f"  Std: {std_power:.2f} dB")
            
            # Find peak using marker
            print("\nFinding peak with Marker 1...")
            try:
                fsw.utilities.write_str("CALC:MARK1:TRAC 1")
                fsw.utilities.write_str("CALC:MARK1:MAX:PEAK")
                peak_freq = float(fsw.utilities.query_str("CALC:MARK1:X?").strip())
                peak_power = float(fsw.utilities.query_str("CALC:MARK1:Y?").strip())
                print(f"✓ Peak: {peak_freq/1e6:.6f} MHz, {peak_power:.2f} dBm")
            except Exception as e:
                print(f"  Could not set marker: {str(e)}")
                # Use numpy to find peak as fallback
                peak_idx = np.argmax(y_dbm)
                peak_freq = freq_axis[peak_idx]
                peak_power = y_dbm[peak_idx]
                print(f"✓ Peak (fallback): {peak_freq/1e6:.6f} MHz, {peak_power:.2f} dBm")
            
            # Add measurement data to DataFrame
            column_name = f"Measurement_{measurement_num}_dBm"
            all_measurements_df[column_name] = y_dbm
            
            # Store peak data
            peak_data_list.append({
                'Measurement_Number': measurement_num,
                'Timestamp': measurement_timestamp,
                'Peak_Frequency_Hz': peak_freq,
                'Peak_Frequency_MHz': peak_freq / 1e6,
                'Peak_Power_dBm': peak_power,
                'Min_Power_dBm': min_power,
                'Max_Power_dBm': max_power,
                'Avg_Power_dBm': avg_power,
                'Std_Power_dB': std_power,
                'Duration_seconds': maxhold_duration
            })
            
            # Wait for interval before next measurement (if not the last one)
            if measurement_num < num_measurements:
                print(f"\n{'=' * 70}")
                print(f"Waiting {interval_minutes} minutes before next measurement...")
                print(f"{'=' * 70}")
                
                wait_start = time.time()
                last_update = 0
                
                while True:
                    elapsed = time.time() - wait_start
                    
                    if elapsed >= interval_seconds:
                        break
                    
                    # Update progress every 10 seconds
                    if int(elapsed / 10) > last_update:
                        last_update = int(elapsed / 10)
                        remaining = interval_seconds - elapsed
                        remaining_minutes = remaining / 60
                        progress = (elapsed / interval_seconds) * 100
                        print(f"  Progress: {progress:.1f}% | Elapsed: {elapsed/60:.1f} min | Remaining: {remaining_minutes:.1f} min")
                    
                    time.sleep(1)
                
                print("\n✓ Wait period completed!")
        
        # ===================================================================
        # SAVE ALL DATA TO CSV FILES
        # ===================================================================
        print("\n" + "=" * 70)
        print("SAVING DATA TO CSV FILES")
        print("=" * 70)
        
        # Save all measurements to single CSV with timestamps in header
        all_measurements_filename = os.path.join(script_dir, f"all_measurements_{session_timestamp}.csv")
        
        # Write CSV with custom header including timestamps
        with open(all_measurements_filename, 'w') as f:
            # Write header comments with measurement timestamps
            f.write("# FSW Repeated Max Hold Measurements\n")
            f.write(f"# Session: {session_timestamp}\n")
            f.write(f"# Frequency Range: {configured_start/1e6:.3f} - {configured_stop/1e6:.3f} MHz\n")
            f.write(f"# Number of Points: {configured_points}\n")
            f.write(f"# Max Hold Duration: {maxhold_duration} seconds\n")
            f.write("#\n")
            f.write("# Measurement Timestamps:\n")
            for i, peak_data in enumerate(peak_data_list, 1):
                f.write(f"#   Measurement_{i}: {peak_data['Timestamp']}\n")
            f.write("#\n")
            
            # Write the dataframe (without adding timestamp columns)
            all_measurements_df.to_csv(f, index=False)
        
        print(f"✓ All measurements saved: {all_measurements_filename}")
        
        # Save peak data to separate CSV
        peak_data_df = pd.DataFrame(peak_data_list)
        peak_data_filename = os.path.join(script_dir, f"peak_data_{session_timestamp}.csv")
        peak_data_df.to_csv(peak_data_filename, index=False)
        print(f"✓ Peak data saved: {peak_data_filename}")
        
        # ===================================================================
        # GENERATE SUMMARY PLOT
        # ===================================================================
        print("\n" + "=" * 70)
        print("GENERATING SUMMARY PLOT")
        print("=" * 70)
        
        plt.figure(figsize=(14, 8))
        
        # Plot all measurements
        colors = plt.cm.viridis(np.linspace(0, 1, num_measurements))
        
        for i in range(1, num_measurements + 1):
            column_name = f"Measurement_{i}_dBm"
            peak_data = peak_data_list[i-1]
            label = f"Meas {i} ({peak_data['Timestamp']})"
            plt.plot(freq_axis / 1e6, all_measurements_df[column_name], 
                    color=colors[i-1], linewidth=1.5, alpha=0.7, label=label)
            
            # Mark peak
            plt.plot(peak_data['Peak_Frequency_MHz'], peak_data['Peak_Power_dBm'], 
                    '*', color=colors[i-1], markersize=12)
        
        plt.xlabel('Frequency (MHz)', fontsize=12)
        plt.ylabel('Power (dBm)', fontsize=12)
        plt.title(f'FSW Repeated Max Hold Measurements\n{num_measurements} measurements, {maxhold_duration}s each', 
                 fontsize=14, fontweight='bold')
        plt.grid(True, alpha=0.3)
        plt.legend(loc='best', fontsize=8)
        plt.tight_layout()
        
        # Save plot
        plot_filename = os.path.join(script_dir, f"measurements_plot_{session_timestamp}.png")
        plt.savefig(plot_filename, dpi=300, bbox_inches='tight')
        print(f"✓ Plot saved: {plot_filename}")
        
        plt.show()
        
        # ===================================================================
        # SUMMARY
        # ===================================================================
        print("\n" + "=" * 70)
        print("MEASUREMENT SUMMARY")
        print("=" * 70)
        print(f"\nTotal measurements completed: {num_measurements}")
        print(f"Frequency range: {configured_start/1e6:.3f} - {configured_stop/1e6:.3f} MHz")
        print(f"Number of points: {configured_points}")
        print(f"Max Hold duration per measurement: {maxhold_duration} seconds")
        
        print("\nPeak Power Summary:")
        for peak_data in peak_data_list:
            print(f"  Meas {peak_data['Measurement_Number']}: {peak_data['Peak_Power_dBm']:.2f} dBm @ {peak_data['Peak_Frequency_MHz']:.3f} MHz")
        
        print(f"\nFiles saved:")
        print(f"  - All measurements: {all_measurements_filename}")
        print(f"  - Peak data: {peak_data_filename}")
        print(f"  - Plot: {plot_filename}")
        
        print("\n" + "=" * 70)
        print("Script completed successfully!")
        print("=" * 70)
        
    except Exception as e:
        print(f"\nERROR: An error occurred!")
        print(f"Details: {str(e)}")
        import traceback
        traceback.print_exc()
        
    finally:
        # Close the connection
        if fsw is not None:
            print("\nClosing connection...")
            fsw.close()
            print("Connection closed.")

if __name__ == "__main__":
    main()
