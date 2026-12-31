from mlcore import train_and_save
 
accuracy = train_and_save()
print(f"Test accuracy: {accuracy:.0%}")
print("Saved model.pkl")
