API_URL = 'https://kminhas21.pythonanywhere.com'

# Chart 4: everything here comes from our published API, not from acc.db
import matplotlib.pyplot as plt
import pandas as pd
import requests
from matplotlib.patches import Patch

response = requests.get(f'{API_URL}/teams', timeout=30)
response.raise_for_status()
api_teams = pd.DataFrame(response.json())
assert len(api_teams), '/teams came back empty: the live site needs the acc.db with games loaded'

rated = api_teams.dropna(subset=['adj_em']).sort_values('adj_em')  # best team ends up on top
colors = {'proven': '#2a78d6', 'battle-tested': '#1baf7a',
          'record flatters': '#eda100', 'unbeaten, soft schedule': '#4a3aa7'}
names = [f'{r.team} ({r.wins}-{r.losses})' for r in rated.itertuples()]

fig, ax = plt.subplots(figsize=(10, 7.5))
bars = ax.barh(names, rated['adj_em'], color=rated['label'].map(colors), height=0.7)
ax.bar_label(bars, fmt='%.1f', padding=3, fontsize=9)
ax.margins(x=0.1)
ax.axvline(0, color='#444444', linewidth=0.8)
ax.grid(axis='x', alpha=0.25)
ax.set_axisbelow(True)
ax.spines[['top', 'right']].set_visible(False)
ax.set_xlabel('Adjusted efficiency margin (points per 100 possessions)')
ax.set_ylabel('ACC team (wins-losses)')

counts = api_teams['label'].value_counts()
ax.set_title(f"{rated.iloc[-1]['team']} has the best efficiency margin in the ACC\n"
             f"Proven teams: {counts.get('proven', 0)} of {len(api_teams)}. "
             f"Records that flatter: {counts.get('record flatters', 0)}")
ax.legend(handles=[Patch(color=c, label=f'{k} ({counts.get(k, 0)})') for k, c in colors.items()],
          loc='lower right', frameon=False)
plt.tight_layout()
plt.show()
