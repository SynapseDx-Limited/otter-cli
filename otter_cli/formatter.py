"""Output formatters for Otter.ai CLI"""

import json
import csv
import io
import sys
from typing import List, Dict, Any
from tabulate import tabulate
from datetime import datetime


class Formatter:
    """Base formatter class"""
    
    @staticmethod
    def format_speeches(speeches: List[Dict[str, Any]], format: str = 'table') -> str:
        """Format list of speeches"""
        if format == 'json':
            return json.dumps(speeches, indent=2, default=str)
        elif format == 'csv':
            return Formatter._speeches_to_csv(speeches)
        else:  # table
            return Formatter._speeches_to_table(speeches)
    
    @staticmethod
    def format_speech(speech: Dict[str, Any], format: str = 'table') -> str:
        """Format single speech details"""
        if format == 'json':
            return json.dumps(speech, indent=2, default=str)
        else:  # table
            return Formatter._speech_to_table(speech)
    
    @staticmethod
    def _speeches_to_table(speeches: List[Dict[str, Any]]) -> str:
        """Convert speeches list to table format"""
        if not speeches:
            return "No speeches found"
        
        headers = ['ID', 'Title', 'Date', 'Duration', 'Speakers']
        rows = []
        
        for i, speech in enumerate(speeches):
            try:
                # Parse date
                if speech is None:
                    continue
                created_at = speech.get('created_at', '')
                if created_at:
                    try:
                        # Convert timestamp to datetime
                        if isinstance(created_at, (int, float)):
                            dt = datetime.fromtimestamp(created_at)
                        else:
                            dt = datetime.fromisoformat(str(created_at).replace('Z', '+00:00'))
                        date_str = dt.strftime('%Y-%m-%d %H:%M')
                    except:
                        date_str = str(created_at)
                else:
                    date_str = 'Unknown'
                
                # Format duration
                duration = speech.get('duration', 0)
                if duration:
                    minutes = int(duration / 60)
                    seconds = int(duration % 60)
                    duration_str = f"{minutes}:{seconds:02d}"
                else:
                    duration_str = 'Unknown'
                
                # Get speakers
                speakers = speech.get('speakers', [])
                speaker_names = [s.get('speaker_name', 'Unknown') for s in speakers[:3] if s is not None]
                if len(speakers) > 3:
                    speaker_names.append(f"(+{len(speakers) - 3} more)")
                speakers_str = ', '.join(speaker_names) if speaker_names else 'No speakers'
                
                rows.append([
                    speech.get('otid', 'Unknown'),
                    speech.get('title', 'Untitled')[:50],
                    date_str,
                    duration_str,
                    speakers_str
                ])
            except Exception:
                # Skip malformed speeches and continue processing
                continue
        
        return tabulate(rows, headers=headers, tablefmt='grid')
    
    @staticmethod
    def _speeches_to_csv(speeches: List[Dict[str, Any]]) -> str:
        """Convert speeches list to CSV format"""
        if not speeches:
            return ""
        
        output = io.StringIO()
        fieldnames = ['otid', 'title', 'created_at', 'duration', 'speaker_count', 'folder_id']
        
        writer = csv.DictWriter(output, fieldnames=fieldnames, extrasaction='ignore')
        writer.writeheader()
        
        for speech in speeches:
            row = speech.copy()
            speakers = speech.get('speakers', [])
            row['speaker_count'] = len([s for s in speakers if s is not None])
            writer.writerow(row)
        
        return output.getvalue()
    
    @staticmethod
    def _speech_to_table(speech: Dict[str, Any]) -> str:
        """Convert single speech to detailed table format"""
        rows = []
        
        # Basic info
        rows.append(['ID', speech.get('otid', 'Unknown')])
        rows.append(['Title', speech.get('title', 'Untitled')])
        rows.append(['Created', speech.get('created_at', 'Unknown')])
        
        # Duration
        duration = speech.get('audio_duration', 0)
        if duration:
            minutes = int(duration / 60)
            seconds = int(duration % 60)
            duration_str = f"{minutes}:{seconds:02d}"
        else:
            duration_str = 'Unknown'
        rows.append(['Duration', duration_str])
        
        # Speakers
        speakers = speech.get('speakers', [])
        if speakers:
            speaker_names = [s.get('speaker_name', 'Unknown') for s in speakers if s is not None]
            if speaker_names:
                rows.append(['Speakers', ', '.join(speaker_names)])
        
        # Summary
        if 'summary' in speech:
            rows.append(['Summary', speech['summary'][:200] + '...' if len(speech['summary']) > 200 else speech['summary']])
        
        # Transcript preview
        if 'transcript' in speech:
            preview = speech['transcript'][:300] + '...' if len(speech['transcript']) > 300 else speech['transcript']
            rows.append(['Transcript Preview', preview])
        
        return tabulate(rows, tablefmt='grid')