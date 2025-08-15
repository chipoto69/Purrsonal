#!/usr/bin/env python3
"""
Keyboard Analytics - Rich data analysis for keyboard logs
Provides lifetime stats, typing speed, patterns, and trends
"""
import json
import csv
from datetime import datetime, timedelta
from pathlib import Path
from collections import Counter, defaultdict
from typing import Dict, List, Tuple, Optional
import statistics

class KeyboardAnalytics:
    def __init__(self, log_dir: Path = None):
        self.log_dir = log_dir or (Path.home() / "Purrsonal" / "keyboard_logs")
        self.data_cache = {}
        
    def load_all_logs(self) -> Dict:
        """Load all historical log files"""
        all_data = {
            'daily_stats': {},
            'total_keystrokes': 0,
            'unique_days': 0,
            'first_log': None,
            'last_log': None
        }
        
        log_files = sorted(self.log_dir.glob("keys_*.json"))
        
        for log_file in log_files:
            try:
                with open(log_file, 'r') as f:
                    data = json.load(f)
                    date_str = log_file.stem.replace("keys_", "")
                    
                    # Store daily data
                    all_data['daily_stats'][date_str] = {
                        'total': data.get('total_keystrokes', sum(data.get('counts', {}).values())),
                        'unique_keys': data.get('unique_keys', len(data.get('counts', {}))),
                        'counts': data.get('counts', {}),
                        'timestamp': data.get('timestamp', None)
                    }
                    
                    # Update totals
                    all_data['total_keystrokes'] += all_data['daily_stats'][date_str]['total']
                    
                    # Track date range
                    if not all_data['first_log']:
                        all_data['first_log'] = date_str
                    all_data['last_log'] = date_str
                    
            except (json.JSONDecodeError, KeyError):
                continue
        
        all_data['unique_days'] = len(all_data['daily_stats'])
        return all_data
    
    def calculate_lifetime_stats(self) -> Dict:
        """Calculate comprehensive lifetime statistics"""
        data = self.load_all_logs()
        
        if not data['daily_stats']:
            return {'error': 'No log data found'}
        
        # Calculate date range
        first_date = datetime.strptime(data['first_log'], '%Y-%m-%d')
        last_date = datetime.strptime(data['last_log'], '%Y-%m-%d')
        days_tracked = (last_date - first_date).days + 1
        
        # Daily averages
        daily_totals = [day['total'] for day in data['daily_stats'].values()]
        
        # Combine all key counts
        all_time_counts = Counter()
        for day_data in data['daily_stats'].values():
            all_time_counts.update(day_data['counts'])
        
        # Calculate typing patterns
        space_count = all_time_counts.get('space', 0)
        backspace_count = all_time_counts.get('delete', 0)
        
        # Estimate words (spaces + 1, roughly)
        estimated_words = space_count
        
        # Error rate (backspaces as % of total)
        error_rate = (backspace_count / data['total_keystrokes'] * 100) if data['total_keystrokes'] > 0 else 0
        
        stats = {
            'lifetime': {
                'total_keystrokes': data['total_keystrokes'],
                'estimated_words': estimated_words,
                'estimated_characters': data['total_keystrokes'] - space_count - backspace_count,
                'days_tracked': days_tracked,
                'active_days': data['unique_days'],
                'first_log': data['first_log'],
                'last_log': data['last_log'],
            },
            'averages': {
                'keystrokes_per_day': round(statistics.mean(daily_totals)) if daily_totals else 0,
                'keystrokes_per_active_day': round(data['total_keystrokes'] / data['unique_days']) if data['unique_days'] > 0 else 0,
                'words_per_day': round(estimated_words / data['unique_days']) if data['unique_days'] > 0 else 0,
            },
            'patterns': {
                'most_used_keys': dict(all_time_counts.most_common(10)),
                'error_rate': round(error_rate, 2),
                'backspaces': backspace_count,
                'spaces': space_count,
            },
            'records': {
                'highest_day': max(daily_totals) if daily_totals else 0,
                'lowest_day': min(daily_totals) if daily_totals else 0,
                'median_day': round(statistics.median(daily_totals)) if daily_totals else 0,
            }
        }
        
        # Add fun comparisons
        stats['comparisons'] = self._generate_comparisons(stats['lifetime']['total_keystrokes'])
        
        return stats
    
    def _generate_comparisons(self, total_keystrokes: int) -> Dict:
        """Generate fun comparisons for total keystrokes"""
        comparisons = {}
        
        # Average novel is ~80,000 words, ~400,000 characters
        novels_written = total_keystrokes / 400000
        comparisons['novels'] = round(novels_written, 1)
        
        # Average book page has ~250 words, ~1500 characters
        pages_written = total_keystrokes / 1500
        comparisons['pages'] = round(pages_written)
        
        # Marathon is 42,195 meters, average keystroke moves finger ~2cm
        marathons_run = (total_keystrokes * 0.02) / 42195
        comparisons['finger_marathons'] = round(marathons_run, 2)
        
        # Mechanical keyboard rated for 50 million keystrokes
        keyboards_worn = total_keystrokes / 50_000_000
        comparisons['keyboards_lifetime'] = round(keyboards_worn * 100, 1)  # as percentage
        
        return comparisons
    
    def analyze_typing_speed(self, session_file: Path = None) -> Dict:
        """Analyze typing speed from a session with timestamps"""
        # Note: Current tracker doesn't store individual timestamps
        # This would require enhancing the tracker to store timing data
        
        if not session_file:
            session_file = self.log_dir / f"keys_{datetime.now().strftime('%Y-%m-%d')}.json"
        
        if not session_file.exists():
            return {'error': 'Session file not found'}
        
        with open(session_file, 'r') as f:
            data = json.load(f)
        
        # Estimate based on session duration and total keystrokes
        if 'session_start' in data and 'timestamp' in data:
            start = datetime.fromisoformat(data['session_start'])
            end = datetime.fromisoformat(data['timestamp'])
            duration_minutes = (end - start).total_seconds() / 60
            
            if duration_minutes > 0:
                total_keys = data.get('total_keystrokes', 0)
                spaces = data.get('counts', {}).get('space', 0)
                
                # Rough estimates
                cpm = round(total_keys / duration_minutes)  # Characters per minute
                wpm = round(spaces / duration_minutes / 5)  # Words per minute (avg 5 chars/word)
                
                return {
                    'session_duration_minutes': round(duration_minutes, 1),
                    'total_keystrokes': total_keys,
                    'characters_per_minute': cpm,
                    'words_per_minute_estimate': wpm,
                    'active_time_estimate': f"{round(duration_minutes * 0.6, 1)} minutes"  # Assume 60% active
                }
        
        return {'error': 'Insufficient timing data in current log format'}
    
    def generate_weekly_report(self) -> Dict:
        """Generate a weekly activity report"""
        data = self.load_all_logs()
        
        # Get last 7 days
        today = datetime.now()
        week_ago = today - timedelta(days=7)
        
        weekly_data = {}
        weekly_total = 0
        
        for i in range(7):
            date = week_ago + timedelta(days=i)
            date_str = date.strftime('%Y-%m-%d')
            
            if date_str in data['daily_stats']:
                daily = data['daily_stats'][date_str]
                weekly_data[date.strftime('%A')] = daily['total']
                weekly_total += daily['total']
            else:
                weekly_data[date.strftime('%A')] = 0
        
        return {
            'weekly_total': weekly_total,
            'daily_breakdown': weekly_data,
            'daily_average': round(weekly_total / 7),
            'most_active_day': max(weekly_data, key=weekly_data.get) if weekly_data else None,
            'least_active_day': min(weekly_data, key=weekly_data.get) if weekly_data else None
        }
    
    def export_lifetime_report(self, output_file: Path = None) -> Path:
        """Export comprehensive lifetime report to JSON"""
        if not output_file:
            output_file = self.log_dir / f"lifetime_report_{datetime.now().strftime('%Y-%m-%d')}.json"
        
        stats = self.calculate_lifetime_stats()
        weekly = self.generate_weekly_report()
        
        report = {
            'generated': datetime.now().isoformat(),
            'lifetime_stats': stats,
            'weekly_report': weekly,
        }
        
        with open(output_file, 'w') as f:
            json.dump(report, f, indent=2)
        
        return output_file
    
    def print_lifetime_summary(self):
        """Print a beautiful lifetime summary"""
        stats = self.calculate_lifetime_stats()
        
        if 'error' in stats:
            print(f"❌ {stats['error']}")
            return
        
        print("\n" + "="*60)
        print("⌨️  LIFETIME KEYBOARD STATISTICS")
        print("="*60)
        
        lt = stats['lifetime']
        print(f"\n📅 Tracking Period: {lt['first_log']} to {lt['last_log']}")
        print(f"   Active Days: {lt['active_days']} / {lt['days_tracked']} total")
        
        print(f"\n🔢 Total Statistics:")
        print(f"   Total Keystrokes: {lt['total_keystrokes']:,}")
        print(f"   Estimated Words: {lt['estimated_words']:,}")
        print(f"   Estimated Characters: {lt['estimated_characters']:,}")
        
        avg = stats['averages']
        print(f"\n📊 Daily Averages:")
        print(f"   Keystrokes per day: {avg['keystrokes_per_day']:,}")
        print(f"   Keystrokes per active day: {avg['keystrokes_per_active_day']:,}")
        print(f"   Words per day: {avg['words_per_day']:,}")
        
        pat = stats['patterns']
        print(f"\n🎯 Patterns:")
        print(f"   Error rate: {pat['error_rate']}%")
        print(f"   Backspaces used: {pat['backspaces']:,}")
        
        print(f"\n🏆 Top 5 Keys:")
        for i, (key, count) in enumerate(list(pat['most_used_keys'].items())[:5], 1):
            print(f"   {i}. {key:10} {count:,}")
        
        comp = stats['comparisons']
        print(f"\n🎨 Fun Comparisons:")
        print(f"   📚 Novels worth of text: {comp['novels']}")
        print(f"   📄 Pages written: {comp['pages']:,}")
        print(f"   🏃 Finger marathons run: {comp['finger_marathons']}")
        print(f"   ⌨️  Keyboard lifetime used: {comp['keyboards_lifetime']}%")
        
        rec = stats['records']
        print(f"\n📈 Records:")
        print(f"   Highest day: {rec['highest_day']:,} keystrokes")
        print(f"   Lowest day: {rec['lowest_day']:,} keystrokes")
        print(f"   Median day: {rec['median_day']:,} keystrokes")
        
        print("\n" + "="*60)

def main():
    import argparse
    
    parser = argparse.ArgumentParser(description="Keyboard Analytics - Analyze your typing patterns")
    parser.add_argument('--lifetime', action='store_true', help='Show lifetime statistics')
    parser.add_argument('--weekly', action='store_true', help='Show weekly report')
    parser.add_argument('--speed', action='store_true', help='Analyze typing speed for today')
    parser.add_argument('--export', action='store_true', help='Export full report to JSON')
    parser.add_argument('--log-dir', type=Path, help='Custom log directory')
    
    args = parser.parse_args()
    
    analytics = KeyboardAnalytics(args.log_dir)
    
    # Default to lifetime if no option specified
    if not any([args.lifetime, args.weekly, args.speed, args.export]):
        args.lifetime = True
    
    if args.lifetime:
        analytics.print_lifetime_summary()
    
    if args.weekly:
        report = analytics.generate_weekly_report()
        print("\n📅 WEEKLY REPORT")
        print("="*40)
        print(f"Total this week: {report['weekly_total']:,} keystrokes")
        print(f"Daily average: {report['daily_average']:,}")
        print("\nDaily breakdown:")
        for day, count in report['daily_breakdown'].items():
            bar = "█" * min(int(count/1000), 50) if count > 0 else "·"
            print(f"  {day:10} {count:6,}  {bar}")
    
    if args.speed:
        speed = analytics.analyze_typing_speed()
        if 'error' in speed:
            print(f"❌ {speed['error']}")
            print("Note: Enhanced timing data requires updating the tracker")
        else:
            print("\n⚡ TYPING SPEED ANALYSIS")
            print("="*40)
            for key, value in speed.items():
                print(f"{key}: {value}")
    
    if args.export:
        output = analytics.export_lifetime_report()
        print(f"✅ Report exported to {output}")

if __name__ == "__main__":
    main()