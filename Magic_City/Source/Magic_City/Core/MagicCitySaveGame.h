#pragma once

#include "CoreMinimal.h"
#include "GameFramework/SaveGame.h"
#include "MagicCitySaveGame.generated.h"

UCLASS()
class MAGIC_CITY_API UMagicCitySaveGame : public USaveGame
{
	GENERATED_BODY()

public:
	UMagicCitySaveGame();

	UPROPERTY(VisibleAnywhere, Category = "SaveData")
	FString SaveSlotName;

	UPROPERTY(VisibleAnywhere, Category = "SaveData")
	uint32 UserIndex;

	UPROPERTY(VisibleAnywhere, BlueprintReadWrite, Category = "Narrative")
	int32 CurrentChapter;

	UPROPERTY(VisibleAnywhere, BlueprintReadWrite, Category = "Narrative")
	FName ActiveProtagonist;

	UPROPERTY(VisibleAnywhere, BlueprintReadWrite, Category = "Narrative")
	TMap<FName, bool> StoryFlags;

	UPROPERTY(VisibleAnywhere, BlueprintReadWrite, Category = "Wanted")
	int32 MarcusSuspicionLevel;

	UPROPERTY(VisibleAnywhere, BlueprintReadWrite, Category = "Wanted")
	int32 ValHeatLevel;

	UPROPERTY(VisibleAnywhere, BlueprintReadWrite, Category = "Player")
	FVector SavedLocation;

	UPROPERTY(VisibleAnywhere, BlueprintReadWrite, Category = "Player")
	FRotator SavedRotation;
};
