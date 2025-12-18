from flask import Flask, render_template, jsonify
import feedparser
import re

app = Flask(__name__)

def parse_title(title):
    match = re.match(r'^(.*?) v (.*?)(,.*)?$', title)
    if match:
        return match.group(1), match.group(2)
    return title, ''

def parse_description(description):
    # More detailed parsing of the description
    details = {
        'summary': description,
        'team1_score': '',
        'team2_score': '',
        'match_status': ''
    }
    
    # Example formats: 
    # 1. West Indies 12/0 (1.1 ov, target 253)
    # 2. England 256/5 lead India 252 by 4 runs
    # This is a best-effort parsing and might not cover all cases.

    # Try to find scores like "256/5"
    scores = re.findall(r'(\d+/\d+|\d+)', description)
    if len(scores) >= 2:
        details['team1_score'] = scores[0]
        details['team2_score'] = scores[1]
    elif len(scores) == 1:
        details['team1_score'] = scores[0]

    # Try to find overs
    overs_match = re.search(r'\((\d+\.?\d*)\s+ov\)', description)
    if overs_match:
        details['match_status'] = f"{overs_match.group(1)} overs"

    # Try to find lead/trail status
    status_match = re.search(r'(lead|trail)s? by (.*)', description)
    if status_match:
        details['match_status'] = f"{status_match.group(0)}"
    
    # Try to find a win status
    win_match = re.search(r'(won by .*)$', description)
    if win_match:
        details['match_status'] = win_match.group(1)
        
    return details


def get_feed_entries():
    rss_url = 'https://static.cricinfo.com/rss/livescores.xml'
    feed = feedparser.parse(rss_url)
    for entry in feed.entries:
        entry['team1'], entry['team2'] = parse_title(entry.title)
        entry['details'] = parse_description(entry.description)
    return feed.entries

@app.route('/')
def index():
    entries = get_feed_entries()
    return render_template('index.html', entries=entries)

@app.route('/refresh')
def refresh():
    entries = get_feed_entries()
    # Create a list of dictionaries to be JSON serialized
    return jsonify([
        {
            'title': entry.title, 
            'team1': entry.team1, 
            'team2': entry.team2, 
            'description': entry.description, 
            'link': entry.link,
            'details': entry.details
        } for entry in entries
    ])

if __name__ == '__main__':
    app.run(debug=True)
