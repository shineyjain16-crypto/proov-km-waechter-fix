\# ServiceRadar — Fleet Maintenance Risk Dashboard



\## 1. The Idea



ServiceRadar is a fleet maintenance dashboard that ranks vehicles by service risk.



It helps fleet managers identify which vehicles deserve attention first, instead of relying only on the existing 80% service-wear warning.



\## 2. Who Benefits?



\*\*Target users:\*\* Fleet managers, transport companies, and vehicle maintenance teams.



\*\*Value:\*\* A clear ranking of vehicles helps teams prioritize inspections, identify additional vehicles that may need attention, and plan maintenance more effectively.



\## 3. What the Dashboard Shows



\- Total vehicles in the fleet.

\- Vehicles flagged under the existing 80% service-wear rule.

\- Average service wear.

\- Additional early warnings.

\- Ranked vehicle risk scores.

\- Service wear and kilometres since last service.

\- Historical breakdown information.



An early warning identifies a vehicle with a risk score of 60 or higher that has not already been flagged by the 80% service rule.



\## 4. How to Run the Demo



1\. Open a terminal in the project folder.

2\. Run:



&#x20;  `python service\_radar.py`



3\. Open this address in a browser:



&#x20;  `http://127.0.0.1:8000/`



4\. Show the fleet summary and ranked vehicle table.

5\. Explain the early-warning column and the existing 80% service rule.

6\. Press Ctrl+C in the terminal to stop the server.



\## 5. Two-Minute Presentation Script



"Fleet managers often have to decide which vehicles need attention first. ServiceRadar helps make that decision easier.



The dashboard analyses historical fleet information and ranks vehicles by service risk. It displays the total fleet, average service wear, vehicles already flagged under the existing 80% service rule, and additional early warnings.



For example, our current dataset contains 120 vehicles. The dashboard identifies 32 vehicles under the existing service rule and highlights 8 additional early warnings.



Managers can inspect each vehicle's risk score, service wear, kilometres since service, and historical breakdown information.



The important difference is that ServiceRadar provides a prioritisation aid rather than simply repeating the existing service threshold.



It is designed to help maintenance teams decide which vehicles to investigate first.



The current version uses historical data, so the risk score is not a proven breakdown prediction. Our next step would be to validate it on new fleet data and improve it using real maintenance feedback.



Our goal is simple: make fleet maintenance decisions clearer and more proactive."



\## 6. Important Limitations



\- The dashboard uses 120 historical vehicles.

\- The risk score was developed using the same historical vehicles it ranks.

\- It has not been validated on new or unseen vehicles.

\- The provisional early-warning threshold is 60.

\- The score is a ranking aid, not a proven breakdown prediction.



The existing 15,000 km service interval and 80% service-wear threshold remain unchanged.



\## 7. Next Upgrade



Validate the risk ranking against new fleet records, collect maintenance feedback, and introduce regularly updated vehicle information.



This would help establish whether ServiceRadar provides reliable additional value beyond the existing service-wear rule.

