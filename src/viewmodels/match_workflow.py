def change_status(current, new):
    if current == "Requested" and new == "Accepted":
        return new
    if current == "Accepted" and new == "Completed":
        return new
    if current == "Declined" and new == "Requested":
        return new
    raise ValueError(f"Invalid change from {current} to {new}")
