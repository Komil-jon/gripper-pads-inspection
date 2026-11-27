set -e
cd "/private/tmp/claude-501/-Users-komiljon--claude-spares-spare-mtVf4K/b008c723-88eb-4a8b-a890-63a648deff06/scratchpad/work"
R=/Users/komiljon/gripper-pads-inspection
python3 -I figs.py $R figs ../in/media/word/media >/dev/null
rm -f figs/fig2_cad.png
python3 -I fig1_system.py figs/fig1_system.png
python3 -I fig2_station.py .. $R figs/fig2_station.png
python3 -I fig3_labels.py $R figs/fig3_labels.png syn_0047 cap_fc714048-e0c6-4367-9b9b-750ba76928fb
python3 -I fig4_scan.py figs/fig4_scan.png
echo figures-ok
