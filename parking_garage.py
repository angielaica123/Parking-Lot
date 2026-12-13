import csv
import re
from collections import deque
from datetime import datetime
from pathlib import Path

MAX = 10        # garage capacity
TYPES = ["Sedan", "SUV", "Hatchback", "Van", "Pickup", "Motorcycle"]
DATA_FILE = Path(__file__).with_name("garage_data.csv")
FIELDS = ["date_time", "plate", "vehicle_type", "activity"]

garage = []    
waiting = deque() 
records = {}    
types = {}      
history = []    


def clean_plate(text):
    """Return the plate as ABC1234, or None if the format is wrong."""
    match = re.fullmatch(r"([A-Z]{3})[- ]?([0-9]{4})", text.strip().upper())
    return match.group(1) + match.group(2) if match else None


def record(plate, activity):
    history.append({
        "date_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "plate": plate,
        "vehicle_type": types[plate],
        "activity": activity,
    })


def add_to_stack(plate):
    garage.append(plate)
    records.setdefault(plate, {"arrivals": 0, "departures": 0})
    records[plate]["arrivals"] += 1


def push(plate, activity="Arrived"):
    add_to_stack(plate)
    record(plate, activity)


def pop(activity="Departed"):
    plate = garage.pop()
    records[plate]["departures"] += 1
    record(plate, activity)
    return plate


def save():
    with open(DATA_FILE, "w", newline="") as f:
        writer = csv.DictWriter(f, FIELDS)
        writer.writeheader()
        writer.writerows(history)


def load():
    if not DATA_FILE.exists():
        return
    with open(DATA_FILE, newline="") as f:
        for row in csv.DictReader(f):
            plate, activity = row["plate"], row["activity"]
            types[plate] = row["vehicle_type"]
            history.append(row)
            if activity == "Joined waiting line":
                waiting.append(plate)
            elif activity == "Left waiting line":
                waiting.remove(plate)
            elif activity in ("Departed", "Departed temporarily"):
                garage.pop()
                records[plate]["departures"] += 1
            else:  # any kind of arrival
                if activity == "Arrived from waiting line":
                    waiting.remove(plate)
                add_to_stack(plate)


def show_counts(plate):
    r = records[plate]
    print(f"  {plate} ({types[plate]}) - arrivals: {r['arrivals']}, departures: {r['departures']}")


def show_garage():
    print(f"\nGARAGE ({len(garage)}/{MAX}), top first:")
    if not garage:
        print("  [empty]")
    for plate in reversed(garage):
        show_counts(plate)
    if waiting:
        print("Waiting line, next first: " + ", ".join(waiting))


def arrive(plate, vehicle_type):
    if plate in garage:
        print(f"{plate} is already inside.")
    elif plate in waiting:
        print(f"{plate} is already in the waiting line.")
    elif len(garage) == MAX:
        types[plate] = vehicle_type
        waiting.append(plate)
        record(plate, "Joined waiting line")
        print(f"Garage is full. {plate} is now in the waiting line.")
    else:
        types[plate] = vehicle_type
        push(plate)
        print(f"{plate} has arrived.")
        show_counts(plate)


def depart(plate):
    if plate in waiting:
        waiting.remove(plate)
        record(plate, "Left waiting line")
        print(f"{plate} left the waiting line.")
        return

    if plate not in garage:
        print(f"{plate} is not in the garage.")
        return

    temp = []  

    while garage[-1] != plate:
        temp.append(pop("Departed temporarily"))
        print(f"{temp[-1]} departs temporarily.")

    pop()
    print(f"{plate} has departed.")

    while temp:
        car = temp.pop()
        print(f"{car} arrives again.")
        push(car, "Returned")

    if waiting:
        car = waiting.popleft()
        push(car, "Arrived from waiting line")
        print(f"{car} arrives from the waiting line.")

    show_counts(plate)


def main():
    load()
    print("PUP PARKING GARAGE")

    while True:
        text = input("\nEnter plate number (or q to quit): ").strip()
        if text.lower() == "q":
            break
        plate = clean_plate(text)
        if not plate:
            print("Use 3 letters and 4 numbers, like ABC1234.")
            continue

        choice = input("Arrival or departure? (a/d): ").strip().lower()
        if choice == "a":
            kind = input(f"Vehicle type ({', '.join(TYPES)}): ").strip().lower()
            matches = [t for t in TYPES if t.lower() == kind]
            if not matches:
                print("Unknown vehicle type.")
                continue
            arrive(plate, matches[0])
        elif choice == "d":
            depart(plate)
        else:
            print("Invalid choice. Use 'a' or 'd'.")
            continue

        save()
        show_garage()

if __name__ == "__main__":
    main()
