import json
import os
import time

import numpy as np
import redis
import settings
from tensorflow.keras.applications import ResNet50
from tensorflow.keras.applications.resnet50 import decode_predictions, preprocess_input
from tensorflow.keras.preprocessing import image

# TODO
# Connect to Redis and assign to variable `db``
# Make use of settings.py module to get Redis settings like host, port, etc.
try:
    db = redis.Redis(host=settings.REDIS_IP, port=settings.REDIS_PORT, db=settings.REDIS_DB_ID)
    print("Connected to Redis successfully!")
except redis.ConnectionError:
    print("Error: Cannot connect to Redis. Make sure Redis is running.")
    exit(1)

# TODO
# Load your ML model and assign to variable `model`
# See https://drive.google.com/file/d/1ADuBSE4z2ZVIdn66YDSwxKv-58U7WEOn/view?usp=sharing
# for more information about how to use this model.
model = ResNet50(include_top=True, weights="imagenet")


def predict(image_name):
    """
    Load image from the corresponding folder based on the image name
    received, then, run our ML model to get predictions.

    Parameters
    ----------
    image_name : str
        Image filename.

    Returns
    -------
    class_name, pred_probability : tuple(str, float)
        Model predicted class as a string and the corresponding confidence
        score as a number.
    """
    
    class_name = None
    pred_probability = None
    # TODO: Implement the code to predict the class of the image_name
    image_path = os.path.join(settings.UPLOAD_FOLDER, image_name)
    print(f"Looking for image: {image_path}")

    # Load image
    if not os.path.exists(image_path):
        raise FileNotFoundError(f"Image not found: {image_path}")

    img = image.load_img(image_path, target_size=(224, 224))
    
    # Apply preprocessing (convert to numpy array, match model input dimensions (including batch) and use the resnet50 preprocessing)
    image_array = image.img_to_array(img)
    image_array = np.expand_dims(image_array, axis=0)
    image_array = preprocess_input(image_array)

    # Get predictions using model methods and decode predictions using resnet50 decode_predictions
    predictions = model.predict(image_array)
    decoded_predictions = decode_predictions(predictions, top=1)[0]

    class_name = decoded_predictions[0][1]  # Class label
    pred_probability = float(decoded_predictions[0][2])  # Confidence score

    # Convert probabilities to float and round it

    return class_name, round(float(pred_probability), 4)


def classify_process():
    """
    Loop indefinitely asking Redis for new jobs.
    When a new job arrives, takes it from the Redis queue, uses the loaded ML
    model to get predictions and stores the results back in Redis using
    the original job ID so other services can see it was processed and access
    the results.

    Load image from the corresponding folder based on the image name
    received, then, run our ML model to get predictions.
    """
    while True:
        # Inside this loop you should add the code to:
        #   1. Take a new job from Redis
        #   2. Run your ML model on the given data
        #   3. Store model prediction in a dict with the following shape:
        #      {
        #         "prediction": str,
        #         "score": float,
        #      }
        #   4. Store the results on Redis using the original job ID as the key
        #      so the API can match the results it gets to the original job
        #      sent
        # Hint: You should be able to successfully implement the communication
        #       code with Redis making use of functions `brpop()` and `set()`.
        # TODO
        # Take a new job from Redis
        q = db.brpop(settings.REDIS_QUEUE)[1]
        # Decode the JSON data for the given job
        q = json.loads(q.decode("utf-8"))
        # Important! Get and keep the original job ID
        job_id = q["id"]
        # Run the loaded ml model (use the predict() function)
        predict_image= predict(q["image"])
        score = predict_image[1]
        prediction = predict_image[0]
        # Prepare a new JSON with the results
        output = {"prediction": prediction, "score": score}

        # Store the job results on Redis using the original
        # job ID as the key
        db.set(job_id, json.dumps(output))
        print(f"Processed job {job_id}: {output}")
        # Sleep for a bit
        time.sleep(settings.SERVER_SLEEP)


if __name__ == "__main__":
    # Now launch process
    print("Launching ML service...")
    classify_process()
